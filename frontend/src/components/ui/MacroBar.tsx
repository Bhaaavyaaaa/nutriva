import { cn } from "@/lib/cn";
import type { Accent } from "@/types";

const barColor: Record<Accent, string> = {
  brand: "bg-brand",
  mint: "bg-mint",
  health: "bg-health",
  attention: "bg-attention",
  danger: "bg-danger",
};

/** A labelled target row with a value and a proportional bar. */
export function MacroBar({
  label,
  value,
  unit,
  fraction,
  accent = "mint",
}: {
  label: string;
  value: number;
  unit: string;
  /** 0..1 width of the bar (relative to some reference). */
  fraction: number;
  accent?: Accent;
}) {
  const pct = Math.max(0, Math.min(1, fraction)) * 100;
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between">
        <span className="text-[0.8rem] text-ink-secondary">{label}</span>
        <span className="metric text-sm font-semibold text-ink">
          {value}
          <span className="ml-0.5 text-[0.7rem] text-ink-muted">{unit}</span>
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-pill bg-elevated">
        <div
          className={cn("h-full rounded-pill transition-[width] duration-700", barColor[accent])}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
