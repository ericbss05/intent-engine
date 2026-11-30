import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const getToken = vi.fn();
vi.mock("@clerk/nextjs", () => ({ useAuth: () => ({ getToken }) }));
vi.mock("next/link", () => ({
  default: ({ href, children }: { href: string; children: React.ReactNode }) => (
    <a href={href}>{children}</a>
  ),
}));

import { CvFlow } from "@/components/cv-flow";
import { checkFile, cvErrorMessage, parseCv } from "@/lib/cv-api";
import {
  CV_LIMITS,
  EMPTY_CV,
  foundVia,
  fromProfile,
  toProfilePayload,
  validationMessages,
  warningMessage,
} from "@/lib/cv-schema";

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const draft = {
  profile_draft: {
    skills: [
      { id: "sql", label: "SQL" },
      { id: "excel", label: "Excel" },
    ],
    languages: [{ lang: "en", level: "C1" }],
    certifications: ["TOEIC 905"],
    education: [{ degree: "Master Finance", school: "ESC", start: "2023", end: "2025" }],
    experiences: [
      {
        title: "Stagiaire",
        company: "ACME",
        start: "2024-06",
        end: "2024-08",
        summary: "Reporting.",
      },
    ],
  },
  evidence: { SQL: "PostgreSQL", Excel: "Excel" },
  warnings: ["sections_removed:interests"],
};
const savedProfile = {
  version: 1,
  dictionary_version: "d1",
  created_at: "2026-11-30T10:00:00Z",
  profile: draft.profile_draft,
};
const pdf = () => new File(["%PDF-1.4 test"], "cv.pdf", { type: "application/pdf" });

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "http://api.test");
  getToken.mockResolvedValue("tok");
});
afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe("cv schema (Zod)", () => {
  it("builds a payload with null for empty dates and nothing else", () => {
    const values = fromProfile(draft.profile_draft);
    values.experiences[0].end = "";
    const payload = toProfilePayload(values);
    expect(payload.experiences[0].end).toBeNull();
    expect(Object.keys(payload).sort()).toEqual(
      ["certifications", "education", "experiences", "languages", "skills"].sort(),
    );
    expect(JSON.stringify(payload)).not.toContain("evidence");
  });

  it("accepts a valid profile and an empty one", () => {
    expect(validationMessages(fromProfile(draft.profile_draft))).toEqual([]);
    expect(validationMessages(EMPTY_CV)).toEqual([]);
  });

  it("rejects bad dates, long summaries, forbidden characters and too many items", () => {
    const base = fromProfile(draft.profile_draft);
    const exp = (patch: object) => ({
      ...base,
      experiences: [{ ...base.experiences[0], ...patch }],
    });
    expect(validationMessages(exp({ start: "2024" }))).toContain(
      "Date : écrire AAAA-MM (2024-06).",
    );
    expect(validationMessages(exp({ start: "06/2024" })).length).toBe(1);
    expect(validationMessages(exp({ summary: "x".repeat(301) })).join()).toContain("300");
    expect(validationMessages(exp({ title: "<b>" })).join()).toContain("caractères non autorisés");
    expect(validationMessages(exp({ title: "  " })).join()).toContain("à compléter");
    const skills = Array.from({ length: CV_LIMITS.skills + 1 }, (_, i) => ({
      id: null,
      label: `s${i}`,
    }));
    expect(validationMessages({ ...base, skills }).join()).toContain("100");
  });

  it("allows a year alone for education only", () => {
    const base = fromProfile(draft.profile_draft);
    expect(base.education[0].start).toBe("2023");
    expect(validationMessages(base)).toEqual([]);
  });

  it("shows the term found only when it differs from the label", () => {
    expect(foundVia("SQL", { SQL: "PostgreSQL" })).toBe("PostgreSQL");
    expect(foundVia("Excel", { Excel: "excel" })).toBeNull();
    expect(foundVia("Python", {})).toBeNull();
  });

  it("translates parser warnings", () => {
    expect(warningMessage("sections_removed:interests")).toContain("ignoré");
    expect(warningMessage("no_section_titles")).toContain("titre");
    expect(warningMessage("unknown")).toBeNull();
  });
});

describe("cv api", () => {
  it("sends the PDF as a raw body (not FormData) with the PDF content type", async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(draft));
    const file = pdf();
    const result = await parseCv("tok", file, fetchMock);
    expect(result.ok).toBe(true);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://api.test/cv/parse");
    expect(init.body).toBe(file);
    expect(init.body).not.toBeInstanceOf(FormData);
    expect(init.headers["Content-Type"]).toBe("application/pdf");
    expect(init.headers.Authorization).toBe("Bearer tok");
  });

  it("turns an unexpected response shape into a handled error", async () => {
    const result = await parseCv("tok", pdf(), vi.fn().mockResolvedValue(json({ nope: 1 })));
    expect(result).toEqual({ ok: false, status: 200, code: "invalid_response" });
  });

  it("checks the file before upload", () => {
    expect(checkFile({ name: "cv.pdf", type: "application/pdf", size: 1000 })).toBeNull();
    expect(checkFile({ name: "cv.docx", type: "application/msword", size: 1000 })).toBe(
      "cv_not_pdf",
    );
    expect(checkFile({ name: "cv.pdf", type: "application/pdf", size: 5 * 1024 * 1024 })).toBe(
      "cv_too_large",
    );
  });

  it("has a clear French message for a scanned PDF and a generic fallback", () => {
    expect(cvErrorMessage("cv_no_text")).toContain("scan");
    expect(cvErrorMessage("cv_no_text")).toContain("à la main");
    expect(cvErrorMessage("whatever")).toContain("erreur");
  });
});

describe("CvFlow", () => {
  function stubApi(routes: Record<string, () => Response>) {
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const key = `${init?.method ?? "GET"} ${new URL(url).pathname}`;
      const handler = routes[key];
      return handler ? handler() : json({ code: "http_404" }, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    return fetchMock;
  }
  const upload = async () => {
    const input = (await screen.findByLabelText("Votre CV")) as HTMLInputElement;
    fireEvent.change(input, { target: { files: [pdf()] } });
  };

  it("shows the upload screen when there is no profile yet", async () => {
    stubApi({});
    render(<CvFlow />);
    expect(await screen.findByLabelText("Votre CV")).toBeInTheDocument();
    expect(screen.getByText(/ni stocké ni conservé/)).toBeInTheDocument();
  });

  it("lets the student correct every detection, then saves only the validated profile", async () => {
    const fetchMock = stubApi({
      "POST /cv/parse": () => json(draft),
      "POST /cv/profile": () => json({ ...savedProfile, version: 1 }, 201),
    });
    render(<CvFlow />);
    await upload();

    // détection affichée, avec le terme trouvé
    expect(await screen.findByText(/trouvé via « PostgreSQL »/)).toBeInTheDocument();
    expect(screen.getByText(/rubriques loisirs/)).toBeInTheDocument();
    expect(screen.getByText(/noms de personnes/)).toBeInTheDocument();

    // retirer, ajouter, corriger
    fireEvent.click(screen.getByRole("button", { name: "Retirer Excel" }));
    expect(screen.queryByText("Excel")).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Nouvelle compétence"), {
      target: { value: "Pilotage de KPI" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Ajouter" }));
    expect(screen.getByText("Pilotage de KPI")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Niveau"), { target: { value: "B2" } });
    fireEvent.change(screen.getByLabelText("Certification 1"), { target: { value: "TOEIC 950" } });
    fireEvent.change(screen.getByLabelText("Résumé de l'expérience 1"), {
      target: { value: "Reporting mensuel." },
    });

    fireEvent.click(screen.getByRole("button", { name: "Enregistrer mon profil" }));
    await screen.findByText(/Profil enregistré \(version 1\)/);

    const call = fetchMock.mock.calls.find(
      ([u, i]) => String(u).endsWith("/cv/profile") && i?.method === "POST",
    )!;
    const body = JSON.parse(String(call[1]!.body));
    expect(body.skills).toEqual([
      { id: "sql", label: "SQL" },
      { id: null, label: "Pilotage de KPI" },
    ]);
    expect(body.languages).toEqual([{ lang: "en", level: "B2" }]);
    expect(body.certifications).toEqual(["TOEIC 950"]);
    expect(body).not.toHaveProperty("evidence");
  });

  it("explains a scanned PDF clearly and offers manual entry", async () => {
    stubApi({ "POST /cv/parse": () => json({ code: "cv_no_text", message: "x" }, 422) });
    render(<CvFlow />);
    await upload();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/scan ou une photo/);
    fireEvent.click(screen.getByRole("button", { name: "Saisir mon profil à la main" }));
    expect(await screen.findByRole("heading", { name: "Compétences" })).toBeInTheDocument();
  });

  it("refuses a non-PDF before any upload", async () => {
    const fetchMock = stubApi({});
    render(<CvFlow />);
    const input = (await screen.findByLabelText("Votre CV")) as HTMLInputElement;
    fireEvent.change(input, {
      target: { files: [new File(["x"], "cv.docx", { type: "application/msword" })] },
    });
    expect(await screen.findByRole("alert")).toHaveTextContent(/n'est pas un PDF/);
    expect(fetchMock.mock.calls.some(([u]) => String(u).endsWith("/cv/parse"))).toBe(false);
  });

  it("blocks saving and lists what to fix when the profile is invalid", async () => {
    const fetchMock = stubApi({ "POST /cv/parse": () => json(draft) });
    render(<CvFlow />);
    await upload();
    await screen.findByText(/trouvé via/);
    fireEvent.change(screen.getByLabelText("Début de l'expérience 1"), {
      target: { value: "juin 2024" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enregistrer mon profil" }));
    const alert = await screen.findByText(/À corriger avant d'enregistrer/);
    expect(
      within(alert.closest("[role=alert]") as HTMLElement).getByText(/AAAA-MM/),
    ).toBeInTheDocument();
    expect(
      fetchMock.mock.calls.some(
        ([u, i]) => String(u).endsWith("/cv/profile") && i?.method === "POST",
      ),
    ).toBe(false);
  });

  it("shows a saved profile and allows editing it without re-uploading", async () => {
    stubApi({ "GET /cv/profile": () => json(savedProfile) });
    render(<CvFlow />);
    expect(await screen.findByText(/Profil enregistré \(version 1\)/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Modifier mon profil" }));
    expect(await screen.findByLabelText("Certification 1")).toHaveValue("TOEIC 905");
    await waitFor(() => expect(screen.queryByText(/trouvé via/)).not.toBeInTheDocument());
  });

  it("asks to finish onboarding when the API refuses", async () => {
    stubApi({ "POST /cv/parse": () => json({ code: "onboarding_required", message: "x" }, 403) });
    render(<CvFlow />);
    await upload();
    expect(await screen.findByRole("alert")).toHaveTextContent(/Terminez d'abord/);
    expect(screen.getByRole("link", { name: /Reprendre l'inscription/ })).toHaveAttribute(
      "href",
      "/onboarding",
    );
  });
});
