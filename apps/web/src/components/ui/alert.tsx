import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Bandeau : lavis doux avec un point de couleur à gauche. Le texte dit toujours la gravité ; le
// point n'est qu'un repère. Le rôle ARIA (alert / status) est choisi par l'appelant selon l'urgence.
export type AlertVariant = "info" | "success" | "danger" | "warning";

const VARIANT_CLASS: Record<AlertVariant, string> = {
  info: "",
  success: "alert-success",
  danger: "alert-danger",
  warning: "alert-warning",
};

function Alert({
  className,
  variant = "info",
  ...props
}: ComponentProps<"div"> & { variant?: AlertVariant }) {
  return (
    <div data-slot="alert" className={cn("alert", VARIANT_CLASS[variant], className)} {...props} />
  );
}

export { Alert };
