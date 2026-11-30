import type { ReactNode } from "react";

import { Alert } from "@/components/ui/alert";
import { Illustration } from "@/components/ui/illustration";

// Erreur de chargement : illustration sans cadre + bandeau qui dit ce qui s'est passé.
export function ErrorState({ children }: { children: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-4">
      <Illustration name="erreur" className="max-w-[200px]" />
      <Alert variant="danger" role="alert">
        {children}
      </Alert>
    </div>
  );
}
