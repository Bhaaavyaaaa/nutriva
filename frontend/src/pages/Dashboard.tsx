import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Sparkles, Info, ChevronDown, Database, Droplet, Plus, ChevronRight, Flame,
} from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { Pill } from "@/components/ui/Pill";
import { Button } from "@/components/ui/Button";
import { RecoveryTimeline } from "@/components/ui/RecoveryTimeline";
import { ErrorState, FullPageLoader } from "@/components/ui/States";
import {
  trackingService,
  type Dashboard as DashboardData,
  type DaySummary,
  type FoodLogEntry,
  type MealSlot,
} from "@/services/tracking";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/cn";

const MEAL_META: { key: MealSlot; label: string; emoji: string; tint: string }[] = [
  { key: "breakfast", label: "Breakfast", emoji: "🍳", tint: "bg-attention/10" },
  { key: "lunch", label: "Lunch", emoji: "🍛", tint: "bg-brand/10" },
  { key: "snack", label: "Snack", emoji: "🍎", tint: "bg-danger/10" },
  { key: "dinner", label: "Dinner", emoji: "🍲", tint: "bg-health/10" },
];

const MACRO_COLOR: Record<string, string> = {
  protein: "bg-brand",
  carbs: "bg-attention",
  fat: "bg-health",
  fiber: "bg-mint",
};

export function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [day, setDay] = useState<DaySummary | null>(null);
  const [logs, setLogs] = useState<FoodLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Dashboard first: it runs the adaptive recovery step for today.
      const d = await trackingService.getDashboard();
      const [s, l] = await Promise.all([trackingService.daySummary(), trackingService.listFoodLog()]);
      setData(d);
      setDay(s);
      setLogs(l);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't load your dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function seed() {
    setSeeding(true);
    try {
      await trackingService.seedDemo();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't load demo data.");
    } finally {
      setSeeding(false);
    }
  }

  if (loading) return <FullPageLoader label="Reading today's state" />;
  if (error || !data || !day)
    return <ErrorState message={error ?? "Couldn't load your dashboard."} onRetry={load} />;

  const today = new Date(data.date + "T00:00:00").toLocaleDateString(undefined, {
    weekday: "long", day: "numeric", month: "long",
  });
  const cal = day.nutrients.find((n) => n.key === "calories")!;
  const macros = day.nutrients.filter((n) => n.key !== "calories");
  const left = Math.max(0, Math.round(cal.target - cal.consumed));
  const over = Math.round(cal.consumed - cal.target);
  const water = day.water;
  const glasses = Math.round(water.consumed / 250);
  const glassTarget = Math.round(water.target / 250);

  return (
    <div className="space-y-6">
      {/* Greeting */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-[0.8rem] font-medium text-ink-muted">{today}</div>
          <h1 className="mt-0.5 text-[1.7rem] font-semibold tracking-tight text-ink">
            {greeting()}, {user?.name?.split(" ")[0]} 👋
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <Pill accent="brand">
            <Sparkles className="h-3 w-3" /> {data.overall_percent}% on track
          </Pill>
          <Button variant="secondary" size="sm" onClick={seed} loading={seeding}>
            <Database className="h-3.5 w-3.5" /> Load demo data
          </Button>
        </div>
      </div>

      {/* Hero: calories left + macros + water */}
      <Card as="feature" className="bg-gradient-to-br from-surface via-surface to-brand/5">
        <div className="flex flex-col gap-7 md:flex-row md:items-center md:gap-10">
          <div className="flex flex-col items-center gap-3">
            <ScoreRing value={cal.percent} size={184} stroke={14} accent={over > 0 ? "attention" : "brand"} label="Calories">
              <div>
                <div className="metric text-[2.4rem] font-semibold text-ink">
                  {over > 0 ? over : left.toLocaleString()}
                </div>
                <div className="mt-1 text-[0.78rem] font-medium text-ink-muted">
                  {over > 0 ? "kcal over" : "kcal left"}
                </div>
              </div>
            </ScoreRing>
            <div className="flex gap-5 text-center text-[0.75rem] text-ink-muted">
              <div>
                <div className="metric text-[1rem] font-semibold text-ink">{Math.round(cal.consumed)}</div>
                eaten
              </div>
              <div>
                <div className="metric text-[1rem] font-semibold text-ink">{Math.round(cal.target)}</div>
                target
              </div>
            </div>
            {cal.recovery_boost > 0 && (
              <Pill accent="brand">+{cal.recovery_boost} kcal recovery</Pill>
            )}
          </div>

          <div className="flex-1 space-y-4">
            {macros.map((n) => (
              <div key={n.key}>
                <div className="mb-1.5 flex items-baseline justify-between text-[0.85rem]">
                  <span className="font-medium text-ink">
                    {n.label}
                    {n.recovery_boost > 0 && (
                      <span className="ml-1.5 text-[0.72rem] font-normal text-brand">+{n.recovery_boost} g recovery</span>
                    )}
                  </span>
                  <span className="metric text-ink-secondary">
                    <span className="font-semibold text-ink">{Math.round(n.consumed)}</span> / {Math.round(n.target)} g
                  </span>
                </div>
                <div className="h-2.5 overflow-hidden rounded-pill bg-elevated">
                  <div
                    className={cn("h-full rounded-pill transition-[width] duration-700", MACRO_COLOR[n.key] ?? "bg-brand")}
                    style={{ width: `${Math.min(100, n.percent)}%` }}
                  />
                </div>
              </div>
            ))}

            <div className="flex items-center justify-between gap-3 rounded-card bg-health/8 px-4 py-3">
              <div className="flex items-center gap-3">
                <div className="grid h-9 w-9 place-items-center rounded-full bg-health/15">
                  <Droplet className="h-4.5 w-4.5 text-health" />
                </div>
                <div>
                  <div className="text-[0.85rem] font-medium text-ink">Water</div>
                  <div className="metric whitespace-nowrap text-[0.75rem] text-ink-muted">
                    {(water.consumed / 1000).toFixed(1)} / {(water.target / 1000).toFixed(1)} L
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-1" aria-label={`${glasses} of ${glassTarget} glasses`}>
                {Array.from({ length: Math.min(glassTarget, 8) }).map((_, i) => (
                  <span
                    key={i}
                    className={cn(
                      "h-5 w-2.5 rounded-b-md rounded-t-sm sm:w-3",
                      i < Math.round((glasses / Math.max(glassTarget, 1)) * Math.min(glassTarget, 8))
                        ? "bg-health"
                        : "bg-health/15",
                    )}
                  />
                ))}
                <span className="metric ml-1.5 whitespace-nowrap text-[0.75rem] text-ink-secondary">
                  {glasses}/{glassTarget}
                </span>
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Meals */}
      <Card>
        <CardHeader
          eyebrow="Today's meals"
          title={`${logs.length ? logs.length + " item" + (logs.length === 1 ? "" : "s") + " logged" : "Nothing logged yet"}`}
          right={
            <Link to="/tracker" className="flex items-center gap-1 text-[0.8rem] font-medium text-brand hover:underline">
              Food diary <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          }
        />
        <div className="grid gap-3 sm:grid-cols-2">
          {MEAL_META.map((m) => {
            const items = logs.filter((l) => l.meal === m.key);
            const kcal = Math.round(items.reduce((a, b) => a + b.calories, 0));
            return (
              <Link
                key={m.key}
                to={`/tracker?meal=${m.key}`}
                className="group flex items-center gap-3 rounded-card border border-line bg-surface p-3.5 transition-shadow hover:shadow-card"
              >
                <div className={cn("grid h-11 w-11 shrink-0 place-items-center rounded-full text-xl", m.tint)}>
                  {m.emoji}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="text-[0.9rem] font-semibold text-ink">{m.label}</div>
                  <div className="truncate text-[0.75rem] text-ink-muted">
                    {items.length ? items.map((i) => i.food_name).join(", ") : "Tap to add food"}
                  </div>
                </div>
                <div className="text-right">
                  {items.length > 0 && <div className="metric text-[0.9rem] font-semibold text-ink">{kcal}</div>}
                  {items.length > 0 && <div className="text-[0.65rem] text-ink-muted">kcal</div>}
                </div>
                <div className="grid h-8 w-8 place-items-center rounded-full bg-brand text-on-brand transition-transform group-hover:scale-105">
                  <Plus className="h-4 w-4" />
                </div>
              </Link>
            );
          })}
        </div>
      </Card>

      {/* Priority + recovery */}
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader eyebrow="Today's priority" title={data.priority_message} />
          <div className="flex items-start gap-3 rounded-card bg-brand/8 p-3.5">
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brand text-on-brand">
              <Flame className="h-4 w-4" />
            </div>
            <p className="text-[0.88rem] leading-relaxed text-ink">{data.adaptive_recommendation}</p>
          </div>

          <details className="group mt-4 border-t border-line pt-3">
            <summary className="flex cursor-pointer list-none items-center gap-2 text-[0.8rem] text-ink-secondary">
              <Info className="h-3.5 w-3.5" />
              Why this?
              {data.ai_generated_why && <Pill accent="brand" className="ml-1">AI</Pill>}
              <ChevronDown className="ml-auto h-4 w-4 transition-transform group-open:rotate-180" />
            </summary>
            <p className="mt-2.5 text-[0.82rem] leading-relaxed text-ink-secondary">{data.why}</p>
          </details>
        </Card>

        <Card>
          <CardHeader
            eyebrow="Adaptive recovery"
            title={data.active_recovery.length ? "Making up a past shortfall" : "No recovery active"}
          />
          {data.active_recovery.length ? (
            <div className="space-y-5">
              {data.active_recovery.map((r) => (
                <RecoveryTimeline key={r.nutrient + r.origin_date} recovery={r} />
              ))}
            </div>
          ) : (
            <p className="text-sm text-ink-muted">
              When you fall short on a nutrient, NUTRIVA spreads the remainder across
              upcoming days within safe limits and shows it here.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}
