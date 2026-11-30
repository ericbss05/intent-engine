import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

function Label({ className, ...props }: ComponentProps<"label">) {
  return <label data-slot="label" className={cn("label", className)} {...props} />;
}

function Hint({ className, ...props }: ComponentProps<"p">) {
  return <p data-slot="hint" className={cn("hint", className)} {...props} />;
}

// Message d'erreur sous le champ : dit quoi corriger. Point rouge + texte rouge, jamais la couleur seule.
function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return (
    <p role="alert" className="error">
      {message}
    </p>
  );
}

export { Label, Hint, FieldError };
