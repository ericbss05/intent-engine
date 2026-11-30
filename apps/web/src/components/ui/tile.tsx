import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Tuile pêche sélectionnable : un grand libellé en bas, une précision en haut. Elle enveloppe une
// case ou un radio natif caché (sr-only, mais focusable) : flèches / espace marchent comme d'habitude.
// Choisie : fond orange et texte encre (le blanc sur orange ne fait que 2,85:1).
function Tile({
  className,
  title,
  hint,
  type = "radio",
  ...props
}: Omit<ComponentProps<"input">, "type" | "title"> & {
  title: string;
  hint?: string;
  type?: "checkbox" | "radio";
}) {
  return (
    <label className={cn("tile", className)}>
      <input type={type} className="sr-only" data-slot="tile" {...props} />
      {hint && <small>{hint}</small>}
      <b>{title}</b>
    </label>
  );
}

function Tiles({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("tiles", className)} {...props} />;
}

export { Tile, Tiles };
