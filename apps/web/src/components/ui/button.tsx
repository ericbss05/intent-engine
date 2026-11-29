import { Button as ButtonPrimitive } from "@base-ui/react/button";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

// Charte v3 : un seul bouton plein par zone (encre), les autres sont des contours ou du texte.
// Pas d'ombre, rayon 8 px, hauteur 40 px. Le focus (anneau encre) vient de globals.css.
const buttonVariants = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-lg border border-transparent text-sm font-medium whitespace-nowrap transition-colors duration-150 outline-none select-none disabled:pointer-events-none disabled:opacity-45 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        default: "bg-ink text-white hover:bg-[#2b2b2b]",
        secondary: "border-input bg-background text-ink hover:border-ink",
        ghost: "bg-transparent text-ink hover:bg-muted",
        // Contour rouge ; l'icône n'a pas de remplissage orange (--icon-fill).
        destructive:
          "border-danger bg-background text-danger [--icon-fill:transparent] hover:bg-danger-bg",
        link: "h-auto px-0 text-ink underline decoration-orange-500 decoration-2 underline-offset-4",
      },
      size: {
        default: "h-10 px-4",
        sm: "h-8 px-3",
        lg: "h-12 px-6 text-base",
        icon: "size-10",
        "icon-sm": "size-8",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

function Button({
  className,
  variant = "default",
  size = "default",
  ...props
}: ButtonPrimitive.Props & VariantProps<typeof buttonVariants>) {
  return (
    <ButtonPrimitive
      data-slot="button"
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  );
}

export { Button, buttonVariants };
