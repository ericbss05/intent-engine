import Image from "next/image";
import { cn } from "@/lib/utils";

// Une seule illustration est conservée par le design v5 : l'écran de confidentialité.
export type IllustrationName = "confidentialite";

// Posée directement sur le fond, sans carte ni cadre. Décorative (alt vide) : le titre et le texte
// à côté disent la même chose.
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
