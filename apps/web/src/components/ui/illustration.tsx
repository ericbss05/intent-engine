import Image from "next/image";
import { cn } from "@/lib/utils";

export type IllustrationName =
  "bienvenue" | "recherche" | "aucun-resultat" | "confidentialite" | "succes" | "erreur";

// Scènes de la charte : posées directement sur le fond blanc, sans carte ni cadre.
// Décoratives (alt vide) : le titre et le texte à côté disent la même chose.
function Illustration({ name, className }: { name: IllustrationName; className?: string }) {
  return (
    <Image
      src={`/brand/illustrations/${name}.svg`}
      alt=""
      width={480}
      height={320}
      className={cn("h-auto w-full max-w-xs", className)}
    />
  );
}

export { Illustration };
