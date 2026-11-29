import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Contour #8F8981 (contraste 3:1 exigé par WCAG 1.4.11) : le filet décoratif ne suffit pas.
export const fieldClass =
  "w-full rounded-lg border border-input bg-background px-3 text-sm text-ink placeholder:text-ink-soft transition-colors duration-150 hover:border-ink aria-invalid:border-danger disabled:opacity-45";

function Input({ className, ...props }: ComponentProps<"input">) {
  return <input data-slot="input" className={cn(fieldClass, "h-10", className)} {...props} />;
}

export { Input };
