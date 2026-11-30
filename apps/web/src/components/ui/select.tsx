import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// <select> natif : accessible au clavier et sur mobile sans code en plus. Le chevron est un petit
// SVG posé par-dessus (currentColor) plutôt qu'une image de fond : pas de couleur en dur.
function Select({ className, ...props }: ComponentProps<"select">) {
  return (
    <span className={cn("select-wrap", className)}>
      <select data-slot="select" className="select" {...props} />
      <svg viewBox="0 0 16 16" aria-hidden="true">
        <path d="M4 6.5l4 4 4-4" />
      </svg>
    </span>
  );
}

export { Select };
