import "@testing-library/jest-dom/vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Chip } from "@/components/ui/chip";
import { Input } from "@/components/ui/input";
import { FieldError, Label } from "@/components/ui/label";
import { Score } from "@/components/ui/score";
import { Segmented } from "@/components/ui/segmented";
import { Select } from "@/components/ui/select";
import { Stepper } from "@/components/ui/stepper";
import { Sun } from "@/components/ui/sun";
import { Switch } from "@/components/ui/switch";
import { Tile } from "@/components/ui/tile";
import { Timeline } from "@/components/ui/timeline";
import { Toast } from "@/components/ui/toast";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("Button", () => {
  it("applique la variante et la taille demandées", () => {
    render(
      <>
        <Button>Enregistrer</Button>
        <Button variant="secondary">Annuler</Button>
        <Button variant="danger" size="sm">
          Supprimer
        </Button>
      </>,
    );
    expect(screen.getByRole("button", { name: "Enregistrer" }).className).toContain("btn-primary");
    expect(screen.getByRole("button", { name: "Annuler" }).className).toContain("btn-secondary");
    const danger = screen.getByRole("button", { name: "Supprimer" });
    expect(danger.className).toContain("btn-danger");
    expect(danger.className).toContain("btn-sm");
  });

  it("appelle onClick, sauf s'il est désactivé", () => {
    const onClick = vi.fn();
    render(
      <>
        <Button onClick={onClick}>Oui</Button>
        <Button onClick={onClick} disabled>
          Non
        </Button>
      </>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Oui" }));
    fireEvent.click(screen.getByRole("button", { name: "Non" }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("signale l'attente avec aria-busy et reste focusable au clavier", () => {
    render(<Button loading>Envoi</Button>);
    const button = screen.getByRole("button", { name: "Envoi" });
    expect(button).toHaveAttribute("aria-busy", "true");
    button.focus();
    expect(document.activeElement).toBe(button);
  });
});

describe("champs", () => {
  it("relie l'étiquette au champ (clic sur le libellé = focus)", () => {
    render(
      <>
        <Label htmlFor="ville">Ville</Label>
        <Input id="ville" />
      </>,
    );
    expect(screen.getByLabelText("Ville")).toBe(screen.getByRole("textbox"));
  });

  it("FieldError : annonce le message, ou n'affiche rien", () => {
    const { rerender } = render(<FieldError message="Entrez un nombre." />);
    expect(screen.getByRole("alert")).toHaveTextContent("Entrez un nombre.");
    rerender(<FieldError />);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("Select : liste native, changement de valeur", () => {
    render(
      <>
        <Label htmlFor="niveau">Niveau</Label>
        <Select id="niveau" defaultValue="l3">
          <option value="l3">Licence 3</option>
          <option value="m1">Master 1</option>
        </Select>
      </>,
    );
    const select = screen.getByLabelText("Niveau") as HTMLSelectElement;
    fireEvent.change(select, { target: { value: "m1" } });
    expect(select.value).toBe("m1");
  });
});

describe("Checkbox, Switch, Chip", () => {
  it("Checkbox : un clic sur le texte coche la case ; désactivée = non cochable", () => {
    const onChange = vi.fn();
    render(
      <>
        <Checkbox onChange={onChange}>J&apos;ai 18 ans</Checkbox>
        <Checkbox disabled>Indisponible</Checkbox>
      </>,
    );
    const box = screen.getByLabelText("J'ai 18 ans") as HTMLInputElement;
    fireEvent.click(screen.getByText("J'ai 18 ans"));
    expect(box.checked).toBe(true);
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText("Indisponible")).toBeDisabled();
  });

  it("Checkbox : la case native est atteignable au clavier", () => {
    render(<Checkbox>Option</Checkbox>);
    const box = screen.getByLabelText("Option");
    expect(box.tabIndex).toBeGreaterThanOrEqual(0);
    box.focus();
    expect(document.activeElement).toBe(box);
  });

  it("Switch : role=switch, bascule au clic", () => {
    render(
      <>
        <Switch id="resume" />
        <Label htmlFor="resume">Résumé</Label>
      </>,
    );
    const sw = screen.getByRole("switch", { name: "Résumé" }) as HTMLInputElement;
    expect(sw.checked).toBe(false);
    fireEvent.click(sw);
    expect(sw.checked).toBe(true);
  });

  it("Chip : coche/décoche, et peut être un radio", () => {
    render(
      <>
        <Chip>Finance</Chip>
        <Chip type="radio" name="x" value="a">
          Choix A
        </Chip>
      </>,
    );
    const chip = screen.getByLabelText("Finance") as HTMLInputElement;
    fireEvent.click(chip);
    expect(chip.checked).toBe(true);
    fireEvent.click(chip);
    expect(chip.checked).toBe(false);
    expect(screen.getByRole("radio", { name: "Choix A" })).toBeInTheDocument();
  });
});

describe("Segmented et Tile", () => {
  function Harness() {
    const [value, setValue] = useState("stage");
    return (
      <Segmented
        label="Type"
        value={value}
        onChange={setValue}
        options={[
          { value: "stage", label: "Stage" },
          { value: "alternance", label: "Alternance" },
        ]}
      />
    );
  }

  it("Segmented : un groupe radio nommé, un seul choix à la fois", () => {
    render(<Harness />);
    expect(screen.getByRole("radiogroup", { name: "Type" })).toBeInTheDocument();
    expect((screen.getByLabelText("Stage") as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByLabelText("Alternance"));
    expect((screen.getByLabelText("Alternance") as HTMLInputElement).checked).toBe(true);
    expect((screen.getByLabelText("Stage") as HTMLInputElement).checked).toBe(false);
  });

  it("Tile : titre + précision, sélectionnable, toujours un vrai radio focusable", () => {
    render(
      <>
        <Tile name="c" value="stage" title="Stage" hint="Quelques mois" />
        <Tile name="c" value="alt" title="Alternance" />
      </>,
    );
    const stage = screen.getByRole("radio", { name: /Stage/ }) as HTMLInputElement;
    expect(screen.getByText("Quelques mois")).toBeInTheDocument();
    fireEvent.click(stage);
    expect(stage.checked).toBe(true);
    stage.focus();
    expect(document.activeElement).toBe(stage);
  });
});

describe("Alert, Badge, Stepper, Score, Sun", () => {
  it("Alert : variante en classe, rôle choisi par l'appelant", () => {
    render(
      <Alert variant="danger" role="alert">
        Échec
      </Alert>,
    );
    const alert = screen.getByRole("alert");
    expect(alert.className).toContain("alert-danger");
    expect(alert).toHaveTextContent("Échec");
  });

  it("Badge : le mot porte l'état, la variante ne change que le point", () => {
    render(<Badge variant="success">Vérifié</Badge>);
    expect(screen.getByText("Vérifié").className).toContain("tag-success");
  });

  it("Stepper : étape courante annoncée en clair et par aria-current", () => {
    render(<Stepper label="Étapes" steps={["Recherche", "Secteurs", "CV"]} current={1} />);
    expect(screen.getByText("Étape 2 sur 3 · Secteurs")).toBeInTheDocument();
    const items = screen.getByRole("list", { name: "Étapes" }).querySelectorAll("li");
    expect(items[0]).toHaveAttribute("data-done");
    expect(items[1]).toHaveAttribute("aria-current", "step");
    expect(items[2]).not.toHaveAttribute("aria-current");
  });

  it("Score : galets + un mot, jamais la couleur seule", () => {
    const { container } = render(<Score value={4} />);
    expect(screen.getByText("Bon")).toBeInTheDocument();
    expect(container.querySelectorAll(".pebbles i.on")).toHaveLength(4);
    expect(container.querySelectorAll(".pebbles i")).toHaveLength(5);
    expect(container.querySelector(".pebbles")).toHaveAttribute("aria-hidden", "true");
  });

  it("Sun : décoratif (aria-hidden), trois couches, taille via --s", () => {
    const { container } = render(<Sun size="200px" />);
    const sun = container.querySelector(".sun") as HTMLElement;
    expect(sun).toHaveAttribute("aria-hidden", "true");
    expect(sun.style.getPropertyValue("--s")).toBe("200px");
    expect(sun.querySelector(".sun-top")).not.toBeNull();
    expect(sun.querySelector(".sun-reflect")).not.toBeNull();
    expect(sun.querySelector(".sun-glow")).not.toBeNull();
  });
});

describe("Timeline", () => {
  const items = [
    { when: "12 mars", title: "Candidature" },
    { when: "2 avril", title: "Entretien" },
  ];

  it("sans IntersectionObserver : frise complète, jamais « armée » (repli visible)", () => {
    vi.stubGlobal("IntersectionObserver", undefined);
    const { container } = render(<Timeline items={items} />);
    const list = container.querySelector("ol.timeline")!;
    expect(list).not.toHaveAttribute("data-armed");
    expect(screen.getByText("Candidature")).toBeInTheDocument();
    expect(screen.getByText("Entretien")).toBeInTheDocument();
  });

  it("avec IntersectionObserver : armée, puis déclenchée à l'entrée dans l'écran", () => {
    let trigger: (entries: { isIntersecting: boolean }[]) => void = () => {};
    class FakeObserver {
      constructor(callback: (entries: { isIntersecting: boolean }[]) => void) {
        trigger = callback;
      }
      observe() {}
      disconnect() {}
    }
    vi.stubGlobal("IntersectionObserver", FakeObserver);
    const { container } = render(<Timeline items={items} />);
    const list = container.querySelector("ol.timeline")!;
    expect(list).toHaveAttribute("data-armed");
    expect(list.className).not.toContain("is-in");
    act(() => trigger([{ isIntersecting: true }]));
    expect(list.className).toContain("is-in");
  });
});

describe("Toast", () => {
  it("annonce poliment (role=status) puis se ferme seule", () => {
    vi.useFakeTimers();
    const onClose = vi.fn();
    render(<Toast onClose={onClose}>Enregistré</Toast>);
    expect(screen.getByRole("status")).toHaveTextContent("Enregistré");
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(screen.getByRole("status").className).toContain("is-out");
    expect(onClose).not.toHaveBeenCalled();
    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
