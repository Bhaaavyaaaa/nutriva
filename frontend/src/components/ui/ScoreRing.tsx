import { cn } from "@/lib/cn";
import type { Accent } from "@/types";

interface ScoreRingProps {
  /** 0-100 */
  value: number;
  size?: number;
  stroke?: number;
  accent?: Accent;
  label?: string;
  sublabel?: string;
  className?: string;
  /** Custom centre content (replaces the default percentage). */
  children?: React.ReactNode;
}

const strokeVar: Record<Accent, string> = {
  brand: "var(--color-brand)",
  mint: "var(--color-mint)",
  health: "var(--color-health)",
  attention: "var(--color-attention)",
  danger: "var(--color-danger)",
};

/**
 * Radial progress ring - the primary way NUTRIVA shows an alignment score.
 * The ring animates from 0 to `value` on mount via a CSS transition on the
 * stroke offset (respects prefers-reduced-motion through the global rule).
 */
export function ScoreRing({
  value,
  size = 132,
  stroke = 10,
  accent = "brand",
  label,
  sublabel,
  className,
  children,
}: ScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);

  return (
    <div
      className={cn("relative inline-grid place-items-center", className)}
      style={{ width: size, height: size }}
      role="img"
      aria-label={`${label ?? "Score"}: ${Math.round(clamped)} percent`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--color-elevated)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={strokeVar[accent]}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 900ms cubic-bezier(0.22,1,0.36,1)" }}
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        {children ?? <div>
          <div className="metric text-[1.9rem] font-semibold text-ink">
            {Math.round(clamped)}
            <span className="text-[1rem] text-ink-muted">%</span>
          </div>
          {label && (
            <div className="mt-0.5 text-[0.7rem] font-medium text-ink-secondary">
              {label}
            </div>
          )}
          {sublabel && <div className="text-[0.65rem] text-ink-muted">{sublabel}</div>}
        </div>}
      </div>
    </div>
  );
}
