import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Case native (compatible react-hook-form `register`) dessinée par CSS : 18 px, contour #8F8981,
// coche blanche sur encre. Le rayon de 5 px suit components.css (à 18 px, 8 px donnerait un rond).
function Checkbox({ className, ...props }: Omit<ComponentProps<"input">, "type">) {
  return (
    <input
      type="checkbox"
      data-slot="checkbox"
      className={cn(
        "mt-0.5 grid size-[18px] shrink-0 appearance-none place-content-center rounded-[5px] border border-input bg-background transition-colors duration-150 hover:border-ink checked:border-ink checked:bg-ink disabled:opacity-45",
        "after:h-[5px] after:w-[9px] after:-translate-y-px after:-rotate-45 after:border-b-2 after:border-l-2 after:border-white after:opacity-0 checked:after:opacity-100",
        className,
      )}
      {...props}
    />
  );
}

// Bouton radio : même gabarit, rond, point encre au centre.
function Radio({ className, ...props }: Omit<ComponentProps<"input">, "type">) {
  return (
    <input
      type="radio"
      data-slot="radio"
      className={cn(
        "mt-0.5 grid size-[18px] shrink-0 appearance-none place-content-center rounded-full border border-input bg-background transition-colors duration-150 hover:border-ink checked:border-ink disabled:opacity-45",
        "after:size-2 after:rounded-full after:bg-ink after:opacity-0 checked:after:opacity-100",
        className,
      )}
      {...props}
    />
  );
}

export { Checkbox, Radio };
