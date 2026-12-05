import { useCallback, useEffect, useState } from "react";
import {
  Sparkles, Plus, Minus, Trash2, ArrowLeftRight,
  ShoppingCart, Info, ChevronDown, Check, X,
} from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Pill } from "@/components/ui/Pill";
import { MacroBar } from "@/components/ui/MacroBar";
import { FullPageLoader, EmptyState } from "@/components/ui/States";
import { ApiError } from "@/services/api";
import {
  mealPlanService, type MealPlan as Plan, type Meal, type SwapOption, type ShoppingList,
} from "@/services/mealplan";
import { cn } from "@/lib/cn";

export function MealPlan() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [mealCount, setMealCount] = useState(4);
  const [pantryFirst, setPantryFirst] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [shopping, setShopping] = useState<ShoppingList | null>(null);

  const load = useCallback(async () => {
    try {
      const p = await mealPlanService.get();
      setPlan(p);
      const count = p.meals.filter((m) => m.day_index === 0).length;
      if (count >= 2 && count <= 4) setMealCount(count);
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 404)) setError("Couldn't load plan.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function generate() {
    setBusy(true);
    setError(null);
    setShopping(null);
    try {
      setPlan(await mealPlanService.generate(mealCount, 1, pantryFirst));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Generation failed.");
    } finally {
      setBusy(false);
    }
  }

  function replaceMeal(updated: Meal) {
    setPlan((p) =>
      p ? { ...p, meals: p.meals.map((m) => (m.id === updated.id ? updated : m)) } : p,
    );
  }

  async function loadShopping() {
    try {
      setShopping(await mealPlanService.shoppingList());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't build the shopping list.");
    }
  }

  if (loading) return <FullPageLoader label="Loading your plan" />;

  // Recomputed from the meals on screen so edits and swaps update the bars
  // immediately (the server's day_totals are only correct at generation time).
  const dayTotals: Record<string, number> = {};
  for (const m of plan?.meals.filter((x) => x.day_index === 0) ?? []) {
    for (const [k, v] of Object.entries(m.totals)) dayTotals[k] = (dayTotals[k] ?? 0) + v;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">My Plan</h1>
        <Pill accent="mint">Personalized</Pill>
      </div>

      {/* Generator controls */}
      <Card accent="brand">
        <div className="flex flex-wrap items-end gap-4">
          <div>
            <span className="mb-1.5 block text-[0.8rem] font-medium text-ink-secondary">Meals per day</span>
            <div className="flex gap-1.5">
              {[2, 3, 4].map((n) => (
                <button
                  key={n}
                  onClick={() => setMealCount(n)}
                  className={cn(
                    "h-9 w-9 rounded-control text-sm transition-colors",
                    mealCount === n ? "bg-brand text-on-brand" : "bg-elevated text-ink-secondary hover:text-ink",
                  )}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
          <label className="flex cursor-pointer items-center gap-2 text-[0.82rem] text-ink-secondary">
            <input
              type="checkbox"
              checked={pantryFirst}
              onChange={(e) => setPantryFirst(e.target.checked)}
              className="h-4 w-4 accent-[var(--color-brand)]"
            />
            Use what I already have (pantry-first)
          </label>
          <Button onClick={generate} loading={busy} className="ml-auto">
            <Sparkles className="h-4 w-4" /> {plan ? "Regenerate" : "Generate plan"}
          </Button>
        </div>
        {error && <p className="mt-3 text-[0.8rem] text-danger">{error}</p>}
      </Card>

      {!plan ? (
        <Card>
          <EmptyState
            icon={<Sparkles className="h-6 w-6" />}
            title="No plan yet"
            description="Generate a personalized, allergy-safe meal plan built around your targets and pantry."
          />
        </Card>
      ) : (
        <>
          {/* Day totals vs targets */}
          <Card as="feature" accent="mint">
            <CardHeader eyebrow="Day total vs target" title="How the plan adds up" />
            {plan.adaptations?.length > 0 && (
              <div className="mb-4 rounded-control border border-brand/30 bg-brand/8 px-3 py-2.5">
                <div className="eyebrow mb-1 text-brand">Adapted for you</div>
                <ul className="space-y-0.5">
                  {plan.adaptations.map((a) => (
                    <li key={a} className="text-[0.8rem] text-ink-secondary">· {a}</li>
                  ))}
                </ul>
              </div>
            )}
            <div className="grid gap-3.5 sm:grid-cols-2">
              {(["calories", "protein", "carbs", "fat", "fiber"] as const).map((k) => (
                <MacroBar
                  key={k}
                  label={k[0].toUpperCase() + k.slice(1)}
                  value={Math.round(dayTotals[k] ?? 0)}
                  unit={`/ ${Math.round(plan.targets[k] ?? 0)} ${k === "calories" ? "kcal" : "g"}`}
                  fraction={(dayTotals[k] ?? 0) / (plan.targets[k] || 1)}
                  accent={k === "protein" ? "brand" : k === "calories" ? "mint" : "health"}
                />
              ))}
            </div>
          </Card>

          {/* Meals */}
          <div className="space-y-4">
            {plan.meals.map((meal) => (
              <MealCard key={meal.id} meal={meal} onChange={replaceMeal} />
            ))}
          </div>

          {/* Shopping list */}
          <Card>
            <CardHeader
              eyebrow="Shopping"
              title="Shopping list"
              right={
                <Button variant="secondary" size="sm" onClick={loadShopping}>
                  <ShoppingCart className="h-3.5 w-3.5" /> Build list
                </Button>
              }
            />
            {shopping ? (
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <div className="eyebrow mb-2">Already have</div>
                  {shopping.already_have.length ? (
                    <ul className="space-y-1.5">
                      {shopping.already_have.map((l) => (
                        <li key={l.name} className="flex items-center gap-2 text-[0.82rem] text-ink-secondary">
                          <Check className="h-3.5 w-3.5 text-brand" /> {l.name}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-[0.78rem] text-ink-muted">Nothing from your pantry used.</p>
                  )}
                </div>
                <div>
                  <div className="eyebrow mb-2">Need to buy</div>
                  <ul className="space-y-1.5">
                    {shopping.need_to_buy.map((l) => (
                      <li key={l.name} className="flex items-center justify-between gap-2 text-[0.82rem] text-ink">
                        <span>{l.name}</span>
                        <span className="text-[0.72rem] text-ink-muted">
                          {l.total_servings} × {l.serving_size}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <p className="text-[0.8rem] text-ink-muted">
                Build a shopping list from this plan, split into what you have and what to buy.
              </p>
            )}
          </Card>
        </>
      )}
    </div>
  );
}

function MealCard({ meal, onChange }: { meal: Meal; onChange: (m: Meal) => void }) {
  const [swapping, setSwapping] = useState(false);
  const [options, setOptions] = useState<SwapOption[] | null>(null);
  const [loadingOpts, setLoadingOpts] = useState(false);
  const [cardError, setCardError] = useState<string | null>(null);

  // Every card action reports failures inline instead of failing silently.
  async function run(action: () => Promise<void>) {
    setCardError(null);
    try {
      await action();
    } catch (err) {
      setCardError(err instanceof Error ? err.message : "That didn't work. Try again.");
    }
  }

  const changeServings = (itemId: number, servings: number) =>
    servings < 0.5
      ? Promise.resolve()
      : run(async () => onChange(await mealPlanService.updateServings(meal.id, itemId, servings)));
  const removeItem = (itemId: number) =>
    run(async () => onChange(await mealPlanService.removeItem(meal.id, itemId)));
  async function openSwap() {
    setSwapping(true);
    setLoadingOpts(true);
    await run(async () => setOptions(await mealPlanService.swapOptions(meal.id)));
    setLoadingOpts(false);
  }
  const applySwap = (opt: SwapOption) =>
    run(async () => {
      const items = opt.items.map((i) => ({ food_id: i.food_id, servings: i.servings }));
      onChange(await mealPlanService.applySwap(meal.id, items));
      setSwapping(false);
      setOptions(null);
    });

  return (
    <Card>
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="eyebrow">{meal.time_label}</span>
            <span className="text-[0.68rem] uppercase tracking-wide text-ink-muted">{meal.meal_type}</span>
          </div>
          <h3 className="mt-0.5 text-[0.98rem] font-semibold text-ink">{meal.name}</h3>
        </div>
        <div className="text-right">
          <div className="metric text-sm font-semibold text-ink">{Math.round(meal.totals.calories)} kcal</div>
          <div className="text-[0.68rem] text-ink-muted">{meal.totals.protein}g protein</div>
        </div>
      </div>

      {/* Items with quantity controls */}
      <ul className="space-y-2">
        {meal.items.map((it) => (
          <li key={it.id} className="flex items-center justify-between gap-3 rounded-control border border-line bg-canvas px-3 py-2">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="truncate text-sm text-ink">{it.food_name}</span>
                {it.from_pantry && (
                  <span className="rounded-pill bg-mint/12 px-1.5 py-0.5 text-[0.58rem] text-mint">pantry</span>
                )}
              </div>
              <div className="text-[0.68rem] text-ink-muted">
                {it.servings} × {it.serving_size}{it.grams != null && ` (${it.grams} g)`} · {Math.round(it.calories)} kcal · {it.protein}g P
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              <button onClick={() => changeServings(it.id, +(it.servings - 0.5).toFixed(1))}
                className="rounded p-1 text-ink-muted hover:text-ink" aria-label="Less">
                <Minus className="h-3.5 w-3.5" />
              </button>
              <span className="metric w-8 text-center text-[0.78rem] text-ink">{it.servings}</span>
              <button onClick={() => changeServings(it.id, +(it.servings + 0.5).toFixed(1))}
                className="rounded p-1 text-ink-muted hover:text-ink" aria-label="More">
                <Plus className="h-3.5 w-3.5" />
              </button>
              <button onClick={() => removeItem(it.id)}
                className="ml-1 rounded p-1 text-ink-muted hover:text-danger" aria-label="Remove">
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </li>
        ))}
      </ul>

      {cardError && <p className="mt-2 text-[0.78rem] text-danger">{cardError}</p>}

      {/* Actions */}
      <div className="mt-3 flex items-center gap-2">
        <Button variant="secondary" size="sm" onClick={openSwap}>
          <ArrowLeftRight className="h-3.5 w-3.5" /> Swap meal
        </Button>
      </div>

      {/* Why */}
      {meal.reasons.length > 0 && (
        <details className="group mt-3 border-t border-line pt-2.5">
          <summary className="flex cursor-pointer list-none items-center gap-2 text-[0.78rem] text-ink-secondary">
            <Info className="h-3.5 w-3.5" /> Why this meal?
            <ChevronDown className="ml-auto h-4 w-4 transition-transform group-open:rotate-180" />
          </summary>
          <ul className="mt-2 space-y-1">
            {meal.reasons.map((r, i) => (
              <li key={i} className="text-[0.78rem] text-ink-muted">· {r}</li>
            ))}
          </ul>
        </details>
      )}

      {/* Swap options */}
      {swapping && (
        <div className="mt-3 rounded-control border border-line-strong bg-elevated p-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-[0.8rem] font-medium text-ink">Safe alternatives</span>
            <button onClick={() => setSwapping(false)} className="text-ink-muted hover:text-ink">
              <X className="h-4 w-4" />
            </button>
          </div>
          {loadingOpts ? (
            <p className="text-[0.78rem] text-ink-muted">Finding alternatives…</p>
          ) : options && options.length ? (
            <div className="space-y-2">
              {options.map((opt, i) => (
                <button
                  key={i}
                  onClick={() => applySwap(opt)}
                  className="flex w-full items-center justify-between gap-3 rounded-control border border-line bg-canvas px-3 py-2 text-left hover:border-brand/50"
                >
                  <span className="text-sm text-ink">{opt.name}</span>
                  <span className="text-[0.7rem] text-ink-muted">
                    {Math.round(opt.totals.calories)} kcal · {opt.totals.protein}g P
                  </span>
                </button>
              ))}
            </div>
          ) : (
            <p className="text-[0.78rem] text-ink-muted">No alternatives available right now.</p>
          )}
        </div>
      )}
    </Card>
  );
}
