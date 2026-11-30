import { cn } from "@/lib/utils";

// État de chargement : un point orange qui respire + un texte (jamais l'animation seule).
// role="status" : annoncé poliment par les lecteurs d'écran.
function Loading({
  children = "Chargement…",
  className,
}: {
  children?: string;
  className?: string;
}) {
  return (
    <p role="status" className={cn("flex items-center gap-3 text-ink-soft", className)}>
      <span className="loader" aria-hidden="true" />
      {children}
    </p>
  );
}

export { Loading };
