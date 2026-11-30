import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Pastille : choix multiple (checkbox) ou unique (radio). Le point orange apparaît quand elle est
// choisie, en plus du fond pêche et du contour encre : l'état ne dépend pas de la seule couleur.
function Chip({
  className,
  children,
  type = "checkbox",
  ...props
}: Omit<ComponentProps<"input">, "type"> & { type?: "checkbox" | "radio" }) {
  return (
    <label className={cn("chip", className)}>
      <input type={type} data-slot="chip" {...props} />
      {children}
    </label>
  );
}

function Chips({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("chips", className)} {...props} />;
}

export { Chip, Chips };
