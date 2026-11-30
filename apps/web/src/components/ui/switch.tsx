import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Interrupteur natif (role="switch") ; l'apparence (rond qui glisse, point orange) est en CSS.
// Toujours à associer à une étiquette visible (<label htmlFor>) ou à un aria-label.
function Switch({ className, ...props }: Omit<ComponentProps<"input">, "type" | "role">) {
  return (
    <input
      type="checkbox"
      role="switch"
      data-slot="switch"
      className={cn("switch", className)}
      {...props}
    />
  );
}

export { Switch };
