import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Interrupteur natif (role="switch"). Pas encore utilisé par un écran : le consentement IA reste
// un bouton explicite (retrait aussi simple que l'accord). Prêt pour les parties suivantes.
function Switch({ className, ...props }: Omit<ComponentProps<"input">, "type" | "role">) {
  return (
    <input
      type="checkbox"
      role="switch"
      data-slot="switch"
      className={cn(
        "relative h-6 w-10 shrink-0 cursor-pointer appearance-none rounded-full bg-input transition-colors duration-150 checked:bg-ink disabled:opacity-45",
        "after:absolute after:top-[3px] after:left-[3px] after:size-[18px] after:rounded-full after:bg-white after:transition-transform after:duration-150 checked:after:translate-x-4",
        className,
      )}
      {...props}
    />
  );
}

export { Switch };
