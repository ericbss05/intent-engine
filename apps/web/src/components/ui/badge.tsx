import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Étiquette : texte simple + petit point de couleur. Le point n'est jamais le seul indice : le mot dit l'état.
export type BadgeVariant = "new" | "neutral" | "success" | "danger";

const VARIANT_CLASS: Record<BadgeVariant, string> = {
  new: "",
  neutral: "tag-neutral",
  success: "tag-success",
  danger: "tag-danger",
};

function Badge({
  className,
  variant = "neutral",
  ...props
}: ComponentProps<"span"> & { variant?: BadgeVariant }) {
  return (
    <span data-slot="badge" className={cn("tag", VARIANT_CLASS[variant], className)} {...props} />
  );
}

export { Badge };
