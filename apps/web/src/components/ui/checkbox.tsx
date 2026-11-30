import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Case à cocher : la case native reste dans le DOM (clavier, lecteurs d'écran, react-hook-form
// `register`) ; la case dessinée est un <span> frère, et la coche se dessine en CSS.
// Les enfants sont le texte de l'étiquette : un clic dessus coche aussi la case.
function Checkbox({
  className,
  children,
  ...props
}: Omit<ComponentProps<"input">, "type"> & { children?: React.ReactNode }) {
  return (
    <label className={cn("check", className)}>
      <input type="checkbox" data-slot="checkbox" {...props} />
      <span className="box" aria-hidden="true">
        <svg viewBox="0 0 16 16">
          <path d="M3.5 8.5l3 3 6-7" />
        </svg>
      </span>
      {children !== undefined && <span>{children}</span>}
    </label>
  );
}

export { Checkbox };
