import { cn } from "@/lib/cn";
import type { ActiveRecovery } from "@/services/tracking";

/**
 * The signature Adaptive Recovery visualization: a deficit on the origin day,
 * redistributed forward across the next days. This is where NUTRIVA's core
 * concept becomes visible.
 */
export function RecoveryTimeline({ recovery }: { recovery: ActiveRecovery }) {
  const unit = recovery.nutrient === "calories" ? "kcal" : "g";
  const label = recovery.nutrient === "calories" ? "Calories" : "Protein";
  const maxAmount = Math.max(
    recovery.deficit,
    ...recovery.allocations.map((a) => a.amount),
    1,
  );

  const fmtDay = (iso: string) =>
    new Date(iso + "T00:00:00").toLocaleDateString(undefined, {
      weekday: "short",
      day: "numeric",
    });

  return (
    <div>
      <div className="mb-3 flex items-center justify-between">
        <div>
          <span className="text-sm font-medium text-ink">{label} recovery</span>
          <p className="text-[0.72rem] text-ink-muted">
            {recovery.deficit}
            {unit} short on {fmtDay(recovery.origin_date)}, spread over{" "}
            {recovery.allocations.length} days
          </p>
        </div>
        <span className="rounded-pill bg-brand/12 px-2.5 py-1 text-[0.7rem] font-medium text-brand">
          +{recovery.total_allocated}
          {unit} redistributed
        </span>
      </div>

      <div className="flex items-end gap-2">
        {/* Origin (the miss) */}
        <Bar
          height={(recovery.deficit / maxAmount) * 100}
          label={fmtDay(recovery.origin_date)}
          value={`-${recovery.deficit}`}
          accent="attention"
        />
        <div className="mb-6 text-ink-muted">→</div>
        {/* Redistribution */}
        {recovery.allocations.map((a) => (
          <Bar
            key={a.date}
            height={(a.amount / maxAmount) * 100}
            label={fmtDay(a.date)}
            value={`+${a.amount}`}
            accent="brand"
          />
        ))}
      </div>

      <p className="mt-3 text-[0.75rem] leading-relaxed text-ink-muted">{recovery.note}</p>
    </div>
  );
}

function Bar({
  height,
  label,
  value,
  accent,
}: {
  height: number;
  label: string;
  value: string;
  accent: "brand" | "attention";
}) {
  return (
    <div className="flex flex-1 flex-col items-center gap-1.5">
      <span
        className={cn(
          "text-[0.68rem] font-medium",
          accent === "brand" ? "text-brand" : "text-attention",
        )}
      >
        {value}
      </span>
      <div className="flex h-20 w-full items-end">
        <div
          className={cn(
            "w-full rounded-t transition-[height] duration-700",
            accent === "brand" ? "bg-brand/70" : "bg-attention/70",
          )}
          style={{ height: `${Math.max(6, height)}%` }}
        />
      </div>
      <span className="text-[0.62rem] text-ink-muted">{label}</span>
    </div>
  );
}
