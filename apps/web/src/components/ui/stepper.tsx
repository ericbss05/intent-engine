import { cn } from "@/lib/utils";

// Étapes : un galet par étape, reliés par des pointillés. Fait = encre, en cours = orange,
// à venir = filet. Le texte de chaque étape est toujours visible (pas seulement la couleur).
function Stepper({ steps, current, label }: { steps: string[]; current: number; label: string }) {
  return (
    <ol aria-label={label} className="flex flex-wrap items-center gap-3 text-sm text-ink-soft">
      {steps.map((name, index) => (
        <li
          key={name}
          aria-current={index === current ? "step" : undefined}
          className={cn("flex items-center gap-3", index === current && "font-medium text-ink")}
        >
          <span className="flex items-center gap-2">
            <span
              aria-hidden
              className={cn(
                "h-2 w-2.5 rounded-full",
                index < current && "bg-ink",
                index === current && "bg-orange-500",
                index > current && "bg-line",
              )}
            />
            {name}
          </span>
          {index < steps.length - 1 && (
            <span aria-hidden className="w-6 border-t border-dotted border-input" />
          )}
        </li>
      ))}
    </ol>
  );
}

export { Stepper };
