import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Icônes de la charte (trait 1,75 px) via le sprite SVG : une seule requête pour les 20 icônes.
// Décoratives par défaut (aria-hidden) : le texte voisin porte le sens.
export type IconName =
  | "search"
  | "briefcase"
  | "map-pin"
  | "calendar"
  | "building"
  | "user"
  | "shield-check"
  | "file"
  | "download"
  | "trash"
  | "mail"
  | "eye"
  | "x-circle"
  | "sparkles"
  | "clock"
  | "check"
  | "arrow-right"
  | "lock"
  | "sliders"
  | "flag";

function Icon({ name, className, ...props }: { name: IconName } & ComponentProps<"svg">) {
  return (
    <svg aria-hidden="true" className={cn("size-5", className)} {...props}>
      <use href={`/brand/icons/sprite.svg#i-${name}`} />
    </svg>
  );
}

export { Icon };
