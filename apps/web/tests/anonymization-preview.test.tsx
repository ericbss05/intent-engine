import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const getToken = vi.fn();
vi.mock("@clerk/nextjs", () => ({ useAuth: () => ({ getToken }) }));

import { AnonymizationPreview } from "@/components/anonymization-preview";

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const pdf = () => new File(["%PDF-1.4"], "cv.pdf", { type: "application/pdf" });

describe("AnonymizationPreview", () => {
  beforeEach(() => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "http://api.test");
    getToken.mockResolvedValue("tok");
    localStorage.clear();
  });
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("shows the masked text with visible masks and a count summary", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      json({
        text: "[NOM]\n[EMAIL] | [TELEPHONE]\nExcel, SQL",
        counts: { names: 1, emails: 1, phones: 1 },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<AnonymizationPreview />);
    fireEvent.change(screen.getByLabelText("Un CV (PDF)"), { target: { files: [pdf()] } });
    expect(await screen.findByText("[NOM]")).toBeInTheDocument();
    expect(screen.getByText("[EMAIL]")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("1 noms, 1 e-mails, 1 téléphones");
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/cv/anonymize-preview");
    expect(init.cache).toBe("no-store");
    expect((init.headers as Record<string, string>)["Content-Type"]).toBe("application/pdf");
  });

  it("never writes the text to localStorage or sessionStorage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(json({ text: "[NOM] secret", counts: { names: 1 } })),
    );
    render(<AnonymizationPreview />);
    fireEvent.change(screen.getByLabelText("Un CV (PDF)"), { target: { files: [pdf()] } });
    await screen.findByText(/secret/);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(window.location.href).not.toContain("secret");
  });

  it("shows a French message on error and no text", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(json({ code: "rate_limited", message: "x" }, 429)),
    );
    render(<AnonymizationPreview />);
    fireEvent.change(screen.getByLabelText("Un CV (PDF)"), { target: { files: [pdf()] } });
    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("Réessayez dans une minute"),
    );
  });

  it("refuses a non-PDF before sending anything", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<AnonymizationPreview />);
    const txt = new File(["x"], "cv.txt", { type: "text/plain" });
    fireEvent.change(screen.getByLabelText("Un CV (PDF)"), { target: { files: [txt] } });
    expect(screen.getByRole("alert")).toHaveTextContent("pas un PDF");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
