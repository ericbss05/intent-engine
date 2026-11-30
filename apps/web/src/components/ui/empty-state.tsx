import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

// État vide : une tuile pêche douce qui dit ce qui manque (et, si possible, quoi faire).
function EmptyState({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("card card-tile p-6 text-sm text-ink-soft", className)}>{children}</div>
  );
}

export { EmptyState };
