import type { ReactNode } from "react";

import { Alert } from "@/components/ui/alert";

// Erreur de chargement : un bandeau qui dit ce qui s'est passé. Le point rouge de l'Alert sert de
// repère, et le texte porte le sens (pas d'illustration depuis le design v5).
export function ErrorState({ children }: { children: ReactNode }) {
  return (
    <Alert variant="danger" role="alert">
      {children}
    </Alert>
  );
}
