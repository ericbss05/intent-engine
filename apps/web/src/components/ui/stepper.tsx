import { cn } from "@/lib/utils";

// Étapes : un point par étape ; fait = encre, en cours = pilule orange, à venir = filet.
// L'information n'est pas portée par la couleur seule : « Étape 2 sur 4 · Nom » est écrit en clair.
function Stepper({
  steps,
  current,
  label,
  className,
}: {
  steps: string[];
  current: number;
  label: string;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-wrap items-center gap-4", className)}>
      <ol className="stepper" aria-label={label}>
        {steps.map((name, index) => (
          <li
            key={name}
            data-done={index < current ? "" : undefined}
            aria-current={index === current ? "step" : undefined}
          >
            <span className="sr-only">{name}</span>
          </li>
        ))}
      </ol>
      <p className="text-sm text-ink-soft">
        Étape {current + 1} sur {steps.length} · {steps[current]}
      </p>
    </div>
  );
}

export { Stepper };
