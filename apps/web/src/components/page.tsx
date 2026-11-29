import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Gabarit commun des pages : colonne de lecture alignée à gauche, une seule apparition (settle).
function PageMain({ className, ...props }: ComponentProps<"main">) {
  return (
    <main
      className={cn(
        "settle mx-auto flex w-full max-w-2xl flex-1 flex-col gap-8 px-6 py-12",
        className,
      )}
      {...props}
    />
  );
}

// Titre de page : 32 px / 600 (DESIGN.md §4).
function PageTitle({ className, ...props }: ComponentProps<"h1">) {
  return <h1 className={cn("text-[2rem] tracking-tight", className)} {...props} />;
}

export { PageMain, PageTitle };
