import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Étiquette : texte simple + petit point de couleur (plus de pastille remplie).
// Le point n'est jamais le seul indice : le mot dit l'état.
const badgeVariants = cva(
  "inline-flex items-center gap-1.5 text-xs font-medium text-ink-soft before:size-1.5 before:rounded-full before:content-['']",
  {
    variants: {
      variant: {
        new: "before:bg-orange-500",
        neutral: "before:bg-input",
        success: "text-success before:bg-success",
        danger: "text-danger before:bg-danger",
      },
    },
    defaultVariants: { variant: "neutral" },
  },
);

function Badge({
  className,
  variant,
  ...props
}: ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return (
    <span data-slot="badge" className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}

export { Badge, badgeVariants };
