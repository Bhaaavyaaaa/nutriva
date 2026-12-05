import { useEffect, useState } from "react";
import { Activity, Sparkles } from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Pill } from "@/components/ui/Pill";
import { RecoveryTimeline } from "@/components/ui/RecoveryTimeline";
import { FullPageLoader, EmptyState, ErrorState } from "@/components/ui/States";
import { trackingService, type Insights as InsightsData } from "@/services/tracking";
import { cn } from "@/lib/cn";

const ACCENT_DOT: Record<string, string> = {
  attention: "bg-attention",
  health: "bg-health",
  brand: "bg-brand",
};

export function Insights() {
  const [data, setData] = useState<InsightsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    setError(null);
    trackingService
      .getInsights()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Couldn't load insights."))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  if (loading) return <FullPageLoader label="Analysing patterns" />;
  if (error || !data) return <ErrorState message={error ?? "Couldn't load insights."} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">
          Recovery &amp; Insights
        </h1>
        <Pill accent="neutral">{data.tracked_days} days tracked</Pill>
      </div>

      {/* Adaptive recovery */}
      <Card accent="brand">
        <CardHeader eyebrow="Adaptive recovery" title="Redistributed targets" />
        {data.active_recovery.length ? (
          <div className="space-y-6">
            {data.active_recovery.map((r) => (
              <RecoveryTimeline key={r.nutrient + r.origin_date} recovery={r} />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={<Sparkles className="h-6 w-6" />}
            title="No recovery active"
            description="Miss a nutrient target and NUTRIVA will spread the remainder across the next few days here."
          />
        )}
      </Card>

      {/* Learned patterns */}
      <Card>
        <CardHeader eyebrow="Habit learning" title="Patterns detected" />
        {data.patterns.length ? (
          <div className="space-y-3">
            {data.patterns.map((p) => (
              <div
                key={p.key}
                className="flex items-start gap-3 rounded-control border border-line bg-canvas p-3.5"
              >
                <span className={cn("mt-1.5 h-2 w-2 shrink-0 rounded-full", ACCENT_DOT[p.accent] ?? "bg-brand")} />
                <div>
                  <div className="text-sm font-medium text-ink">{p.title}</div>
                  <p className="mt-0.5 text-[0.8rem] text-ink-secondary">{p.detail}</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            icon={<Activity className="h-6 w-6" />}
            title="Not enough tracking data yet"
            description="Track a few days (or load demo data on the dashboard) and NUTRIVA will surface recurring patterns."
          />
        )}
      </Card>
    </div>
  );
}
