"use client";

import { useId } from "react";
import { cn } from "@/lib/utils";

// Segment à 2 ou 3 options : de vrais boutons radio natifs, le curseur qui glisse est du CSS
// (:has(input:checked)). Au-delà de 3 options, utiliser des pastilles (Chip).
export type SegmentedOption = { value: string; label: string };

function Segmented({
  options,
  value,
  onChange,
  label,
  name,
  className,
}: {
  options: readonly SegmentedOption[];
  value: string;
  onChange: (value: string) => void;
  label: string;
  name?: string;
  className?: string;
}) {
  const generated = useId();
  const groupName = name ?? generated;
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={cn("seg", className)}
      data-n={options.length === 3 ? 3 : 2}
    >
      {options.map((option) => (
        <label key={option.value}>
          <input
            type="radio"
            name={groupName}
            value={option.value}
            checked={value === option.value}
            onChange={() => onChange(option.value)}
          />
          {option.label}
        </label>
      ))}
    </div>
  );
}

export { Segmented };
