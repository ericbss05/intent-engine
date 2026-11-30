import { Button as ButtonPrimitive } from "@base-ui/react/button";
import { cn } from "@/lib/utils";

// Design v5 : un seul bouton plein (encre, « primary ») par zone ; les autres sont gris doux,
// discrets ou « danger » (texte rouge sur gris doux). Le style vient des classes .btn de
// components.css (portées depuis le pack) ; ici on choisit seulement la bonne combinaison.
export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "sm" | "md" | "lg";

const VARIANT_CLASS: Record<ButtonVariant, string> = {
  primary: "btn-primary",
  secondary: "btn-secondary",
  ghost: "btn-ghost",
  danger: "btn-danger",
};

const SIZE_CLASS: Record<ButtonSize, string> = { sm: "btn-sm", md: "", lg: "btn-lg" };

export function buttonClass(variant: ButtonVariant = "primary", size: ButtonSize = "md") {
  return cn("btn", VARIANT_CLASS[variant], SIZE_CLASS[size]);
}

function Button({
  className,
  variant = "primary",
  size = "md",
  loading = false,
  ...props
}: ButtonPrimitive.Props & { variant?: ButtonVariant; size?: ButtonSize; loading?: boolean }) {
  return (
    <ButtonPrimitive
      data-slot="button"
      // aria-busy : le point orange « qui respire » s'affiche (CSS) et le clic est ignoré.
      aria-busy={loading || undefined}
      className={cn(buttonClass(variant, size), className)}
      {...props}
    />
  );
}

export { Button };
