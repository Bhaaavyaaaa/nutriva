import { Check } from "lucide-react";
import { cn } from "@/lib/cn";
import type { Accent } from "@/types";

const selectedRing: Record<Accent, string> = {
  brand: "border-brand/70 bg-brand/10",
  mint: "border-mint/70 bg-mint/10",
  health: "border-health/70 bg-health/10",
  attention: "border-attention/70 bg-attention/10",
  danger: "border-danger/70 bg-danger/10",
};

const checkColor: Record<Accent, string> = {
  brand: "text-brand",
  mint: "text-mint",
  health: "text-health",
  attention: "text-attention",
  danger: "text-danger",
};

interface OptionCardProps {
  label: string;
  description?: string;
  selected: boolean;
  onClick: () => void;
  accent?: Accent;
}

/** A selectable tile - used for both single-choice and multi-choice grids. */
export function OptionCard({
  label,
  description,
  selected,
  onClick,
  accent = "brand",
}: OptionCardProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={cn(
        "flex items-start justify-between gap-3 rounded-control border p-3.5 text-left transition-colors",
        selected
          ? selectedRing[accent]
          : "border-line-strong bg-canvas hover:border-ink-muted",
      )}
    >
      <span>
        <span className="block text-sm font-medium text-ink">{label}</span>
        {description && (
          <span className="mt-0.5 block text-[0.75rem] text-ink-muted">
            {description}
          </span>
        )}
      </span>
      <span
        className={cn(
          "mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full border",
          selected ? `${checkColor[accent]} border-current` : "border-line-strong",
        )}
      >
        {selected && <Check className="h-3.5 w-3.5" strokeWidth={3} />}
      </span>
    </button>
  );
}
