import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

// Garde-fous du design v5, vérifiés sur le code source lui-même :
//  - aucune couleur hexadécimale en dur hors de tokens.css (tout passe par les tokens) ;
//  - aucune référence aux illustrations supprimées (seule « confidentialite » reste).
const SRC = join(__dirname, "../src");

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

const files = walk(SRC).filter((f) => /\.(tsx?|css)$/.test(f));

describe("règles du design v5", () => {
  it("n'écrit aucune couleur #rrggbb hors de tokens.css", () => {
    const offenders: string[] = [];
    for (const file of files) {
      if (file.endsWith("tokens.css")) continue;
      readFileSync(file, "utf8")
        .split("\n")
        .forEach((line, i) => {
          // « #fff » dans une URL d'ancre (/brand/icons/sprite.svg#i-trash) n'est pas une couleur :
          // on cherche un # précédé d'un espace, d'une apostrophe, d'un guillemet ou de deux-points.
          if (/(^|[\s:'"(,])#[0-9a-fA-F]{3,8}\b/.test(line)) {
            offenders.push(`${relative(SRC, file)}:${i + 1}: ${line.trim()}`);
          }
        });
    }
    expect(offenders).toEqual([]);
  });

  it("ne référence plus les illustrations supprimées", () => {
    const removed =
      /\b(bienvenue|aucun-resultat|succes|recherche)\.svg|name="(bienvenue|recherche|succes|erreur|aucun-resultat)"/;
    const offenders = files
      .filter((f) => removed.test(readFileSync(f, "utf8")))
      .map((f) => relative(SRC, f));
    expect(offenders).toEqual([]);
  });

  it("référence au moins l'illustration conservée, et elle existe", () => {
    const used = files.some((f) => readFileSync(f, "utf8").includes('name="confidentialite"'));
    expect(used).toBe(true);
    expect(
      statSync(join(__dirname, "../public/brand/illustrations/confidentialite.svg")).isFile(),
    ).toBe(true);
  });
});
