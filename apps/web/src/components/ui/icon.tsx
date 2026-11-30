import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Icônes de la charte (trait 1,75 px, couleur du texte voisin : currentColor) via un sprite SVG.
// Décoratives par défaut (aria-hidden) : le texte voisin porte le sens.
export type IconName = "trash" | "download" | "arrow-right";

function Icon({ name, className, ...props }: { name: IconName } & ComponentProps<"svg">) {
  return (
    <svg aria-hidden="true" className={cn("size-5", className)} {...props}>
      <use href={`/brand/icons/sprite.svg#i-${name}`} />
    </svg>
  );
}

export { Icon };
