import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Bandeau : un filet de 2 px à gauche, pas de boîte. La couleur du filet indique la gravité.
// Le rôle ARIA (alert / status) est choisi par l'appelant selon l'urgence du message.
const alertVariants = cva("border-l-2 py-1 pl-4 text-sm leading-relaxed text-ink", {
  variants: {
    variant: {
      info: "border-orange-500",
      success: "border-success",
      danger: "border-danger",
      warning: "border-warning",
    },
  },
  defaultVariants: { variant: "info" },
});

function Alert({
  className,
  variant,
  ...props
}: ComponentProps<"div"> & VariantProps<typeof alertVariants>) {
  return <div data-slot="alert" className={cn(alertVariants({ variant }), className)} {...props} />;
}

export { Alert, alertVariants };
