import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

function Label({ className, ...props }: ComponentProps<"label">) {
  return (
    <label data-slot="label" className={cn("text-sm font-medium text-ink", className)} {...props} />
  );
}

function Hint({ className, ...props }: ComponentProps<"p">) {
  return <p data-slot="hint" className={cn("text-xs text-ink-soft", className)} {...props} />;
}

// Message d'erreur sous le champ : dit quoi corriger (DESIGN.md §7). Rouge + texte, jamais la couleur seule.
function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return (
    <p role="alert" className="text-xs text-danger">
      {message}
    </p>
  );
}

export { Label, Hint, FieldError };
