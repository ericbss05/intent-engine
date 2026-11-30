import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

// Gabarit commun des pages : colonne de lecture alignée à gauche. `wide` : page à deux colonnes
// (questionnaire + récapitulatif). Aucune animation d'entrée ici : seule la page d'accueil en a une.
function PageMain({ className, wide, ...props }: ComponentProps<"main"> & { wide?: boolean }) {
  return (
    <main
      className={cn(
        "mx-auto flex w-full flex-1 flex-col gap-10 px-6 pt-8 pb-24",
        wide ? "max-w-5xl" : "max-w-2xl",
        className,
      )}
      {...props}
    />
  );
}

// Titre de page : serif fin (h1 de globals.css), sans taille imposée ici.
function PageTitle({ className, ...props }: ComponentProps<"h1">) {
  return <h1 className={className} {...props} />;
}

export { PageMain, PageTitle };
