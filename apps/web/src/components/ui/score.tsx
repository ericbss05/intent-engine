import { cn } from "@/lib/utils";

// Score en galets : toujours accompagné d'un mot (DESIGN.md §6), donc lisible sans voir la couleur.
export const SCORE_WORDS = ["Faible", "Limité", "Correct", "Bon", "Très bon"] as const;

function Score({
  value,
  className,
  word,
}: {
  /** Nombre de galets allumés, de 1 à 5. */
  value: 1 | 2 | 3 | 4 | 5;
  className?: string;
  /** Mot affiché ; par défaut celui de SCORE_WORDS. */
  word?: string;
}) {
  const text = word ?? SCORE_WORDS[value - 1];
  return (
    <span className={cn("score", className)}>
      <span className="pebbles" aria-hidden="true">
        {SCORE_WORDS.map((_, index) => (
          <i
            key={index}
            className={index < value ? "on" : undefined}
            style={{ "--k": index } as React.CSSProperties}
          />
        ))}
      </span>
      <span>
        <span className="sr-only">Pertinence : </span>
        {text}
      </span>
    </span>
  );
}

export { Score };
