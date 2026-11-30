import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ErrorState } from "@/components/error-state";
import { NavLink } from "@/components/nav-link";
import { EmptyState } from "@/components/ui/empty-state";
import { Loading } from "@/components/ui/loading";

vi.mock("next/navigation", () => ({ usePathname: () => "/cv" }));

afterEach(cleanup);

describe("états vide / chargement / erreur", () => {
  it("Loading : un texte annoncé (role=status), pas seulement une animation", () => {
    render(<Loading />);
    expect(screen.getByRole("status")).toHaveTextContent("Chargement…");
  });

  it("ErrorState : message annoncé en alerte, sans illustration", () => {
    const { container } = render(<ErrorState>Impossible de charger.</ErrorState>);
    expect(screen.getByRole("alert")).toHaveTextContent("Impossible de charger.");
    expect(container.querySelector("img")).toBeNull();
  });

  it("EmptyState : dit ce qui manque", () => {
    render(<EmptyState>Aucune compétence détectée.</EmptyState>);
    expect(screen.getByText("Aucune compétence détectée.")).toBeInTheDocument();
  });
});

describe("NavLink", () => {
  it("marque la page courante avec aria-current (pas seulement la couleur)", () => {
    render(
      <>
        <NavLink href="/cv">Mon CV</NavLink>
        <NavLink href="/account">Mon compte</NavLink>
      </>,
    );
    expect(screen.getByRole("link", { name: "Mon CV" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Mon compte" })).not.toHaveAttribute("aria-current");
  });
});
