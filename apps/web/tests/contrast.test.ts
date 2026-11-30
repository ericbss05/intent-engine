import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// Les couleurs sont lues dans le VRAI fichier de tokens (src/app/tokens.css) : si quelqu'un change
// une couleur, ce test recalcule les contrastes (formule WCAG 2.x) et échoue sous le seuil.
const css = readFileSync(join(__dirname, "../src/app/tokens.css"), "utf8");

function token(name: string): string {
  const match = new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})\\b`).exec(css);
  if (!match) throw new Error(`Token --${name} introuvable (ou pas en #rrggbb) dans tokens.css`);
  return match[1]!;
}

// Luminance relative d'une couleur sRGB (WCAG) : on « décompresse » chaque canal (gamma) puis on
// pondère selon la sensibilité de l'œil (vert > rouge > bleu).
function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
}

// [texte, fond, usage]. Seuil 4,5:1 : texte courant (< 24 px).
const TEXT_PAIRS: [string, string, string][] = [
  ["ink", "paper", "texte sur le fond"],
  ["ink", "surface", "texte sur carte et champ"],
  ["ink", "tile", "texte sur tuile pêche"],
  ["ink", "tile-hover", "texte encre sur tuile survolée"],
  ["ink", "mist", "bouton secondaire, pastille, segment choisi"],
  ["ink", "mist-hover", "bouton secondaire survolé"],
  ["ink", "orange-500", "texte sur surface orange (panneau, tuile choisie)"],
  ["ink", "orange-400", "texte sur le disque du soleil / monogramme soleil"],
  ["white", "ink", "bouton plein encre"],
  ["white", "ink-hover", "bouton plein encre survolé"],
  ["ink-soft", "paper", "texte secondaire"],
  ["ink-soft", "surface", "texte secondaire sur carte"],
  ["ink-soft", "tile", "texte secondaire sur ligne de résultat survolée (.row:hover)"],
  ["ink-soft", "mist", "libellé de segment non choisi"],
  ["orange-text", "paper", "lien de navigation courant"],
  ["orange-text", "tile", "petit texte orange sur tuile"],
  ["orange-text", "tile-hover", "petit texte orange sur tuile survolée"],
  ["danger", "paper", "message d'erreur"],
  ["danger", "mist", "bouton danger"],
  ["danger", "mist-hover", "bouton danger survolé"],
  ["danger", "danger-bg", "bandeau d'erreur"],
  ["success", "success-bg", "bandeau de succès"],
  ["success", "paper", "étiquette de succès"],
  ["warning", "warning-bg", "bandeau d'avertissement"],
];

// Seuil 3:1 : grands titres (≥ 24 px) et composants graphiques (contour de champ, WCAG 1.4.11).
const LARGE_PAIRS: [string, string, string][] = [
  ["orange-600", "paper", "grands titres orange (≥ 24 px)"],
  ["orange-600", "surface", "grands titres orange sur carte"],
  ["border-input", "paper", "contour de champ"],
  ["border-input", "surface", "contour de champ sur carte"],
];

describe("contrastes des tokens", () => {
  it.each(TEXT_PAIRS)("%s sur %s ≥ 4,5:1 (%s)", (fg, bg) => {
    expect(contrast(token(fg), token(bg))).toBeGreaterThanOrEqual(4.5);
  });

  it.each(LARGE_PAIRS)("%s sur %s ≥ 3:1 (%s)", (fg, bg) => {
    expect(contrast(token(fg), token(bg))).toBeGreaterThanOrEqual(3);
  });

  it("garde-fou : le blanc sur orange-500 reste interdit (sous 3:1 même en grand)", () => {
    // Si ce test échoue, c'est que --orange-500 a changé : revoir la règle de DESIGN.md §1.
    expect(contrast(token("white"), token("orange-500"))).toBeLessThan(3);
  });

  it("l'orange des grands titres ne suffit PAS pour du petit texte", () => {
    expect(contrast(token("orange-600"), token("paper"))).toBeLessThan(4.5);
  });
});
