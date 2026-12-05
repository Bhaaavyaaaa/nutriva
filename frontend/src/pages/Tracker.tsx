import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Plus, Minus, Trash2, Search, GlassWater, Droplet, ChevronLeft, ChevronRight,
  Star, Clock, Copy, X, CalendarDays,
} from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";
import { MacroBar } from "@/components/ui/MacroBar";
import { FullPageLoader, EmptyState, ErrorState } from "@/components/ui/States";
import {
  trackingService, isoDate, addDays,
  type DaySummary, type FoodLogEntry, type MealSlot, type RecentFood, type WaterEntry,
} from "@/services/tracking";
import { nutritionService, type RecommendedFood } from "@/services/nutrition";
import { cn } from "@/lib/cn";
import type { Accent } from "@/types";

const MEALS: MealSlot[] = ["breakfast", "lunch", "snack", "dinner"];
const PORTIONS = [0.5, 1, 1.5, 2, 3];
const GRAM_PRESETS = [50, 100, 150, 200, 250];
type Unit = "serving" | "g";
const WATER_PRESETS = [200, 250, 500];
type Tab = "search" | "recent" | "favourites";

// Each nutrient keeps one colour (same as Home), so a fresh morning isn't a
// screen full of red warnings.
const NUTRIENT_ACCENT: Record<string, Accent> = {
  calories: "brand", protein: "brand", carbs: "attention", fat: "health",
  fiber: "mint", water: "health",
};
const accentFor = (key: string): Accent => NUTRIENT_ACCENT[key] ?? "brand";

function defaultMeal(): MealSlot {
  const h = new Date().getHours();
  if (h < 11) return "breakfast";
  if (h < 16) return "lunch";
  if (h < 19) return "snack";
  return "dinner";
}

function dayLabel(iso: string, today: string): string {
  if (iso === today) return "Today";
  if (iso === addDays(today, -1)) return "Yesterday";
  return new Date(iso + "T00:00:00").toLocaleDateString(undefined, {
    weekday: "short", day: "numeric", month: "short",
  });
}

export function Tracker() {
  const [params] = useSearchParams();
  const today = isoDate(new Date());
  const [date, setDate] = useState(today);
  const [summary, setSummary] = useState<DaySummary | null>(null);
  const [logs, setLogs] = useState<FoodLogEntry[]>([]);
  const [water, setWater] = useState<WaterEntry[]>([]);
  const [foods, setFoods] = useState<RecommendedFood[]>([]);
  const [recent, setRecent] = useState<RecentFood[]>([]);
  const [favs, setFavs] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [tab, setTab] = useState<Tab>("search");
  const [query, setQuery] = useState("");
  const [meal, setMeal] = useState<MealSlot>(
    (MEALS as string[]).includes(params.get("meal") ?? "") ? (params.get("meal") as MealSlot) : defaultMeal(),
  );
  const [picked, setPicked] = useState<RecommendedFood | null>(null);
  const [portion, setPortion] = useState(1);
  const [unit, setUnit] = useState<Unit>("serving");
  const [grams, setGrams] = useState(100);
  const [busy, setBusy] = useState(false);

  const refreshDay = useCallback(async (d: string) => {
    const [s, l, w] = await Promise.all([
      trackingService.daySummary(d),
      trackingService.listFoodLog(d),
      trackingService.listWater(d),
    ]);
    setSummary(s);
    setLogs(l);
    setWater(w);
  }, []);

  const refreshShortcuts = useCallback(async () => {
    const [r, f] = await Promise.all([trackingService.recentFoods(), trackingService.favorites()]);
    setRecent(r);
    setFavs(new Set(f));
  }, []);

  useEffect(() => {
    (async () => {
      setFoods(await nutritionService.listFoods());
      await Promise.all([refreshDay(today), refreshShortcuts()]);
      setLoading(false);
    })().catch(() => {
      setLoadFailed(true);
      setLoading(false);
    });
  }, [today, refreshDay, refreshShortcuts]);

  useEffect(() => {
    if (!loading) refreshDay(date).catch(() => setError("Couldn't load that day."));
  }, [date, loading, refreshDay]);

  async function act(action: () => Promise<void>) {
    setError(null);
    setBusy(true);
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That didn't work. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const foodById = useMemo(() => new Map(foods.map((f) => [f.id, f])), [foods]);

  const list: { food: RecommendedFood; hint?: string }[] = useMemo(() => {
    if (tab === "recent") {
      return recent.map((r) => ({
        food: r.food,
        hint: `usually ${r.last_servings} × · eaten ${r.times}×`,
      }));
    }
    if (tab === "favourites") {
      return [...favs].map((id) => foodById.get(id)).filter(Boolean).map((f) => ({ food: f! }));
    }
    const q = query.trim().toLowerCase();
    const base = q ? foods.filter((f) => f.name.toLowerCase().includes(q)) : foods;
    return base.slice(0, q ? 16 : 8).map((f) => ({ food: f }));
  }, [tab, recent, favs, foodById, foods, query]);

  function pick(food: RecommendedFood, servings?: number) {
    setPicked(food);
    setPortion(servings ?? 1);
    setGrams(Math.round((servings ?? 1) * food.serving_grams));
  }

  // Nutrition preview for whatever amount is entered (servings or grams).
  const factor = picked ? (unit === "g" ? grams / picked.serving_grams : portion) : 0;
  const amountOk = unit === "g" ? grams > 0 && factor <= 10 : portion > 0 && portion <= 10;

  const addPicked = () =>
    act(async () => {
      if (!picked) return;
      await trackingService.logFoodOn(picked.id, unit === "g" ? grams : portion, unit, meal, date);
      setNotice(
        `Added ${unit === "g" ? `${grams} g` : `${portion} ×`} ${picked.name} to ${meal}.`,
      );
      setPicked(null);
      await Promise.all([refreshDay(date), refreshShortcuts()]);
    });

  const toggleFav = (food: RecommendedFood) =>
    act(async () => {
      const on = !favs.has(food.id);
      await trackingService.setFavorite(food.id, on);
      setFavs((prev) => {
        const next = new Set(prev);
        if (on) next.add(food.id);
        else next.delete(food.id);
        return next;
      });
    });

  const changeServings = (entry: FoodLogEntry, servings: number) =>
    servings < 0.5
      ? Promise.resolve()
      : act(async () => {
          await trackingService.updateFoodLog(entry.id, { servings });
          await refreshDay(date);
        });

  const removeLog = (id: number) =>
    act(async () => {
      await trackingService.deleteFoodLog(id);
      await refreshDay(date);
    });

  const copyFromPrevious = (m: MealSlot) =>
    act(async () => {
      const from = addDays(date, -1);
      const r = await trackingService.copyMeal(from, date, m);
      setNotice(
        r.created.length
          ? `Copied ${r.created.length} item${r.created.length === 1 ? "" : "s"} from ${dayLabel(from, today).toLowerCase()}'s ${m}.` +
              (r.skipped ? ` ${r.skipped} skipped (no longer safe for you).` : "")
          : r.skipped
            ? "Nothing copied: those foods are no longer safe for your profile."
            : `Nothing was logged for ${m} on ${dayLabel(from, today).toLowerCase()}.`,
      );
      await Promise.all([refreshDay(date), refreshShortcuts()]);
    });

  const addWater = (ml: number) =>
    act(async () => {
      await trackingService.logWaterOn(ml, date);
      await refreshDay(date);
    });

  const removeWater = (id: number) =>
    act(async () => {
      await trackingService.deleteWater(id);
      await refreshDay(date);
    });

  if (loading) return <FullPageLoader label="Loading tracker" />;
  if (loadFailed)
    return <ErrorState message="Couldn't load the tracker." onRetry={() => window.location.reload()} />;

  const isToday = date === today;
  const byMeal = MEALS.map((m) => ({ meal: m, items: logs.filter((l) => l.meal === m) }));
  const waterRow = summary?.water;

  return (
    <div className="space-y-6">
      {/* Header + date navigation */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Food Diary</h1>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setDate(addDays(date, -1))}
            className="rounded-control bg-elevated p-2 text-ink-secondary hover:text-ink"
            aria-label="Previous day"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <label className="relative flex items-center gap-2 rounded-control bg-elevated px-3 py-1.5 text-sm text-ink">
            <CalendarDays className="h-3.5 w-3.5 text-ink-muted" />
            {dayLabel(date, today)}
            <input
              type="date"
              value={date}
              max={today}
              onChange={(e) => e.target.value && setDate(e.target.value)}
              className="absolute inset-0 cursor-pointer opacity-0"
              aria-label="Pick a date"
            />
          </label>
          <button
            onClick={() => setDate(addDays(date, 1))}
            disabled={isToday}
            className="rounded-control bg-elevated p-2 text-ink-secondary hover:text-ink disabled:opacity-30"
            aria-label="Next day"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
          {!isToday && (
            <Button variant="ghost" size="sm" onClick={() => setDate(today)}>Today</Button>
          )}
        </div>
      </div>

      {!isToday && (
        <p className="-mt-3 text-[0.78rem] text-ink-muted">
          You're viewing a past day. Anything you add or change is saved to that day.
        </p>
      )}
      {error && <p className="text-[0.8rem] text-danger">{error}</p>}
      {notice && (
        <div className="flex items-center justify-between gap-3 rounded-control border border-brand/30 bg-brand/8 px-3 py-2 text-[0.8rem] text-ink-secondary">
          {notice}
          <button onClick={() => setNotice(null)} aria-label="Dismiss"><X className="h-3.5 w-3.5" /></button>
        </div>
      )}

      {/* Day totals */}
      {summary && (
        <Card accent="mint">
          <div className="grid gap-3.5 sm:grid-cols-2">
            {summary.nutrients.map((n) => (
              <MacroBar
                key={n.key}
                label={n.label + (n.recovery_boost > 0 ? `  ·  +${n.recovery_boost} recovery` : "")}
                value={Math.round(n.consumed)}
                unit={`/ ${Math.round(n.target)} ${n.unit}`}
                fraction={n.percent / 100}
                accent={accentFor(n.key)}
              />
            ))}
            {waterRow && (
              <MacroBar
                label="Water"
                value={Math.round(waterRow.consumed)}
                unit={`/ ${Math.round(waterRow.target)} ml`}
                fraction={waterRow.percent / 100}
                accent={accentFor("water")}
              />
            )}
          </div>
        </Card>
      )}

      {/* Add food */}
      <Card>
        <CardHeader eyebrow="Log food" title={`Add to ${dayLabel(date, today).toLowerCase()}`} />

        <div className="mb-3 flex flex-wrap gap-1.5">
          {MEALS.map((m) => (
            <button
              key={m}
              onClick={() => setMeal(m)}
              className={cn(
                "rounded-pill px-3 py-1.5 text-[0.78rem] capitalize transition-colors",
                meal === m ? "bg-brand text-on-brand" : "bg-elevated text-ink-secondary hover:text-ink",
              )}
            >
              {m}
            </button>
          ))}
        </div>

        <div className="mb-3 flex gap-1 rounded-control bg-elevated p-1 text-[0.8rem]">
          {([
            ["search", "Search", Search],
            ["recent", "Recent", Clock],
            ["favourites", "Favourites", Star],
          ] as const).map(([key, label, Icon]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={cn(
                "flex flex-1 items-center justify-center gap-1.5 rounded-[0.5rem] py-1.5 transition-colors",
                tab === key ? "bg-surface text-ink" : "text-ink-muted hover:text-ink",
              )}
            >
              <Icon className="h-3.5 w-3.5" /> {label}
            </button>
          ))}
        </div>

        {tab === "search" && (
          <div className="relative mb-3">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" />
            <Field
              label=""
              placeholder="Search safe foods…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="pl-9"
            />
          </div>
        )}

        <div className="grid gap-2 sm:grid-cols-2">
          {list.map(({ food: f, hint }) => (
            <div
              key={f.id}
              className={cn(
                "flex items-center justify-between gap-2 rounded-control border bg-canvas p-3 transition-colors",
                picked?.id === f.id ? "border-brand" : "border-line-strong hover:border-ink-muted",
              )}
            >
              <button
                onClick={() => pick(f, tab === "recent" ? recent.find((r) => r.food.id === f.id)?.last_servings : undefined)}
                className="min-w-0 flex-1 text-left"
              >
                <div className="truncate text-sm font-medium text-ink">{f.name}</div>
                <div className="text-[0.7rem] text-ink-muted">
                  {f.serving_size} · {f.calories} kcal · {f.protein}g P
                  {hint && <span className="ml-1 text-ink-secondary">· {hint}</span>}
                </div>
              </button>
              <button
                onClick={() => toggleFav(f)}
                aria-label={favs.has(f.id) ? "Remove from favourites" : "Add to favourites"}
                className="rounded p-1"
              >
                <Star className={cn("h-4 w-4", favs.has(f.id) ? "fill-attention text-attention" : "text-ink-muted hover:text-ink")} />
              </button>
              <button onClick={() => pick(f)} aria-label={`Add ${f.name}`} className="rounded p-1">
                <Plus className="h-4 w-4 text-brand" />
              </button>
            </div>
          ))}
          {list.length === 0 && (
            <p className="text-sm text-ink-muted">
              {tab === "recent"
                ? "Foods you log will appear here for one-tap logging."
                : tab === "favourites"
                  ? "Tap ☆ on any food to keep it here."
                  : "No matching safe foods."}
            </p>
          )}
        </div>

        {/* Portion picker */}
        {picked && (
          <div className="mt-4 rounded-control border border-brand/40 bg-brand/5 p-3.5">
            <div className="mb-2 flex items-center justify-between gap-3">
              <div className="text-sm font-medium text-ink">{picked.name}</div>
              <button onClick={() => setPicked(null)} aria-label="Cancel" className="text-ink-muted hover:text-ink">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mb-2 flex items-center justify-between gap-3">
              <span className="text-[0.72rem] text-ink-muted">
                How much? 1 serving = {picked.serving_size} ({picked.serving_grams} g)
              </span>
              <div className="flex rounded-pill bg-elevated p-0.5 text-[0.75rem]">
                {(["serving", "g"] as const).map((u) => (
                  <button
                    key={u}
                    onClick={() => setUnit(u)}
                    className={cn(
                      "rounded-pill px-3 py-1 transition-colors",
                      unit === u ? "bg-surface font-medium text-ink shadow-card" : "text-ink-muted",
                    )}
                  >
                    {u === "serving" ? "Servings" : "Grams"}
                  </button>
                ))}
              </div>
            </div>
            {unit === "serving" ? (
              <div className="flex flex-wrap items-center gap-1.5">
                {PORTIONS.map((p) => (
                  <button
                    key={p}
                    onClick={() => setPortion(p)}
                    className={cn(
                      "rounded-pill px-3 py-1.5 text-[0.8rem] transition-colors",
                      portion === p ? "bg-brand text-on-brand" : "bg-elevated text-ink-secondary hover:text-ink",
                    )}
                  >
                    {p === 0.5 ? "½" : p === 1.5 ? "1½" : p}
                  </button>
                ))}
                <input
                  type="number"
                  min={0.25}
                  max={10}
                  step={0.25}
                  value={portion}
                  onChange={(e) => setPortion(Number(e.target.value))}
                  className="metric w-20 rounded-control border border-line-strong bg-surface px-2 py-1.5 text-sm text-ink"
                  aria-label="Custom servings"
                />
              </div>
            ) : (
              <div className="flex flex-wrap items-center gap-1.5">
                {GRAM_PRESETS.map((g) => (
                  <button
                    key={g}
                    onClick={() => setGrams(g)}
                    className={cn(
                      "rounded-pill px-3 py-1.5 text-[0.8rem] transition-colors",
                      grams === g ? "bg-brand text-on-brand" : "bg-elevated text-ink-secondary hover:text-ink",
                    )}
                  >
                    {g} g
                  </button>
                ))}
                <div className="flex items-center gap-1">
                  <input
                    type="number"
                    min={1}
                    max={3000}
                    step={5}
                    value={grams}
                    onChange={(e) => setGrams(Number(e.target.value))}
                    className="metric w-24 rounded-control border border-line-strong bg-surface px-2 py-1.5 text-sm text-ink"
                    aria-label="Grams"
                  />
                  <span className="text-[0.8rem] text-ink-muted">g</span>
                </div>
              </div>
            )}
            {!amountOk && (
              <p className="mt-2 text-[0.75rem] text-danger">Enter an amount up to 10 servings.</p>
            )}
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <span className="metric text-[0.8rem] text-ink-secondary">
                {Math.round(picked.calories * factor)} kcal · {(picked.protein * factor).toFixed(1)} g protein
                {unit === "serving" && <> · {Math.round(picked.serving_grams * portion)} g</>}
              </span>
              <Button size="sm" onClick={addPicked} loading={busy} disabled={!amountOk}>
                Add to {meal}
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* The day's log, meal by meal */}
      <Card>
        <CardHeader
          eyebrow={`Logged ${dayLabel(date, today).toLowerCase()}`}
          title={`${logs.length} item${logs.length === 1 ? "" : "s"}`}
        />
        <div className="space-y-4">
          {byMeal.map(({ meal: m, items }) => (
            <div key={m}>
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <span className="eyebrow capitalize">{m}</span>
                <button
                  onClick={() => copyFromPrevious(m)}
                  className="flex items-center gap-1 text-[0.72rem] text-ink-muted hover:text-ink"
                >
                  <Copy className="h-3 w-3" /> Same as {dayLabel(addDays(date, -1), today).toLowerCase()}
                </button>
              </div>
              {items.length === 0 ? (
                <p className="rounded-control border border-dashed border-line px-3 py-2 text-[0.75rem] text-ink-muted">
                  Nothing logged.
                </p>
              ) : (
                <ul className="divide-y divide-line rounded-control border border-line">
                  {items.map((l) => (
                    <li key={l.id} className="flex items-center justify-between gap-3 px-3 py-2">
                      <div className="min-w-0">
                        <div className="truncate text-sm text-ink">{l.food_name}</div>
                        <div className="metric text-[0.7rem] text-ink-muted">
                          {l.grams != null && (
                            <GramEditor
                              grams={l.grams}
                              onSave={(g) =>
                                act(async () => {
                                  await trackingService.updateFoodLog(l.id, { grams: g });
                                  await refreshDay(date);
                                })
                              }
                            />
                          )}
                          {Math.round(l.calories)} kcal · {l.protein} g P
                        </div>
                      </div>
                      <div className="flex shrink-0 items-center gap-1">
                        <button onClick={() => changeServings(l, +(l.servings - 0.5).toFixed(2))}
                          className="rounded p-1 text-ink-muted hover:text-ink" aria-label="Less">
                          <Minus className="h-3.5 w-3.5" />
                        </button>
                        <span className="metric w-9 text-center text-[0.78rem] text-ink">{l.servings}×</span>
                        <button onClick={() => changeServings(l, +(l.servings + 0.5).toFixed(2))}
                          className="rounded p-1 text-ink-muted hover:text-ink" aria-label="More">
                          <Plus className="h-3.5 w-3.5" />
                        </button>
                        <button onClick={() => removeLog(l.id)}
                          className="ml-1 rounded p-1 text-ink-muted hover:text-danger" aria-label="Remove">
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
        {logs.length === 0 && (
          <EmptyState
            className="mt-4"
            icon={<GlassWater className="h-6 w-6" />}
            title="Nothing logged yet"
            description="Pick a food above, or copy a meal from the day before."
          />
        )}
      </Card>

      {/* Water */}
      <Card accent="health">
        <CardHeader
          eyebrow="Hydration"
          title="Water"
          right={
            waterRow && (
              <span className="metric text-sm text-ink-secondary">
                {Math.round(waterRow.consumed)} / {Math.round(waterRow.target)} ml
              </span>
            )
          }
        />
        <div className="flex flex-wrap gap-2">
          {WATER_PRESETS.map((ml) => (
            <Button key={ml} variant="secondary" size="sm" onClick={() => addWater(ml)}>
              <Droplet className="h-3.5 w-3.5 text-health" /> +{ml} ml
            </Button>
          ))}
        </div>
        {water.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {water.map((w) => (
              <span key={w.id} className="inline-flex items-center gap-1 rounded-pill bg-elevated px-2.5 py-1 text-[0.72rem] text-ink-secondary">
                {w.amount_ml} ml
                <button onClick={() => removeWater(w.id)} aria-label="Remove water entry" className="hover:text-danger">
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        )}
        <p className="mt-2 text-[0.72rem] text-ink-muted">
          Missed water isn't carried to the next day — it's a same-day goal.
        </p>
      </Card>
    </div>
  );
}

/** Tap the grams to type an exact amount. */
function GramEditor({ grams, onSave }: { grams: number; onSave: (g: number) => Promise<void> }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(String(grams));
  if (!editing)
    return (
      <button
        onClick={() => { setValue(String(grams)); setEditing(true); }}
        className="mr-1.5 rounded bg-elevated px-1.5 py-0.5 text-ink-secondary hover:text-ink"
        title="Change amount in grams"
      >
        {grams} g
      </button>
    );
  return (
    <span className="mr-1.5 inline-flex items-center gap-1">
      <input
        autoFocus
        type="number"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={async (e) => {
          if (e.key === "Enter" && Number(value) > 0) { await onSave(Number(value)); setEditing(false); }
          if (e.key === "Escape") setEditing(false);
        }}
        className="w-16 rounded border border-line-strong bg-surface px-1 py-0.5 text-ink"
        aria-label="Grams"
      />
      g
      <button
        onClick={async () => { if (Number(value) > 0) { await onSave(Number(value)); setEditing(false); } }}
        className="font-medium text-brand"
      >
        Save
      </button>
    </span>
  );
}
