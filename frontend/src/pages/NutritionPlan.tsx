import { useEffect, useState } from "react";
import { ChevronDown, ShieldCheck, Info } from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { MacroBar } from "@/components/ui/MacroBar";
import { Pill } from "@/components/ui/Pill";
import { FullPageLoader, EmptyState } from "@/components/ui/States";
import {
  nutritionService,
  type NutritionTargets,
  type RecommendationsResponse,
} from "@/services/nutrition";
import { cn } from "@/lib/cn";

/** Human labels for the food tags that appear in reasons/chips. */
const TAG_LABEL: Record<string, string> = {
  high_protein: "High protein",
  high_iron: "Iron-rich",
  high_fiber: "High fibre",
  low_gi: "Low GI",
  low_sodium: "Low sodium",
  lean: "Lean",
  omega3: "Omega-3",
  whole_grain: "Whole grain",
  legume: "Legume",
  leafy_green: "Leafy green",
  vitamin_c: "Vitamin C",
  healthy_fat: "Healthy fat",
  high_sugar: "High sugar",
  high_sat_fat: "High saturated fat",
  fried: "Fried",
  high_sodium: "High sodium",
};

const goodTags = new Set([
  "high_protein", "high_iron", "high_fiber", "low_gi", "low_sodium",
  "lean", "omega3", "whole_grain", "legume", "leafy_green", "vitamin_c", "healthy_fat",
]);

export function NutritionPlan() {
  const [targets, setTargets] = useState<NutritionTargets | null>(null);
  const [recs, setRecs] = useState<RecommendationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [t, r] = await Promise.all([
          nutritionService.getTargets(),
          nutritionService.getRecommendations(),
        ]);
        setTargets(t);
        setRecs(r);
      } catch {
        setError("Couldn't load your plan. Make sure your profile is complete.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <FullPageLoader label="Building your plan" />;

  if (error || !targets || !recs) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Nutrition Plan</h1>
        <Card>
          <EmptyState title="Plan unavailable" description={error ?? "Please try again."} />
        </Card>
      </div>
    );
  }

  // Bar references (relative scale so bars are visually meaningful).
  const proteinKcal = targets.protein_g * 4;
  const carbKcal = targets.carbs_g * 4;
  const fatKcal = targets.fat_g * 9;
  const maxKcal = Math.max(proteinKcal, carbKcal, fatKcal);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Nutrition Plan</h1>
        <Pill accent="mint">Personalized</Pill>
      </div>

      {/* Targets */}
      <Card as="feature" accent="mint">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:gap-8">
          <div className="flex items-center gap-5">
            <ScoreRing
              value={100}
              accent="mint"
              label="Daily kcal"
              sublabel={`${targets.calories}`}
            />
          </div>
          <div className="grid flex-1 gap-3.5 sm:grid-cols-2">
            <MacroBar label="Protein" value={targets.protein_g} unit="g" fraction={proteinKcal / maxKcal} accent="brand" />
            <MacroBar label="Carbs" value={targets.carbs_g} unit="g" fraction={carbKcal / maxKcal} accent="mint" />
            <MacroBar label="Fat" value={targets.fat_g} unit="g" fraction={fatKcal / maxKcal} accent="attention" />
            <MacroBar label="Fibre" value={targets.fiber_g} unit="g" fraction={targets.fiber_g / 40} accent="health" />
          </div>
        </div>

        <details className="group mt-5 border-t border-line pt-4">
          <summary className="flex cursor-pointer list-none items-center gap-2 text-[0.8rem] text-ink-secondary">
            <Info className="h-3.5 w-3.5" />
            Why these targets?
            <ChevronDown className="ml-auto h-4 w-4 transition-transform group-open:rotate-180" />
          </summary>
          <div className="mt-3 space-y-1.5 text-[0.8rem] text-ink-muted">
            <p><span className="text-ink-secondary">Calories:</span> {targets.rationale.calories}</p>
            <p><span className="text-ink-secondary">Protein:</span> {targets.rationale.protein}</p>
            <p><span className="text-ink-secondary">Fibre:</span> {targets.rationale.fiber}</p>
            <p><span className="text-ink-secondary">Water:</span> {targets.rationale.water} ({targets.water_ml} ml/day)</p>
          </div>
        </details>
      </Card>

      {/* Safety line */}
      <div className="flex flex-wrap items-center gap-2 text-[0.8rem] text-ink-secondary">
        <ShieldCheck className="h-4 w-4 text-brand" />
        Showing <span className="font-medium text-ink">{recs.safe_candidates}</span> of{" "}
        {recs.total_candidates} foods that are safe for you.
        {recs.excluded_allergens.length > 0 && (
          <span className="text-ink-muted">
            Excluded: {recs.excluded_allergens.join(", ")}.
          </span>
        )}
      </div>

      {/* Recommendations */}
      <div>
        <CardHeader eyebrow="Recommended for you" title="Top picks to help you hit today's targets" />
        {recs.recommendations.length === 0 ? (
          <Card>
            <EmptyState title="No matches" description="Try adjusting your dietary preference or allergies." />
          </Card>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {recs.recommendations.map((r) => (
              <Card key={r.food.id} className="flex flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h4 className="font-medium text-ink">{r.food.name}</h4>
                    <p className="mt-0.5 text-[0.72rem] text-ink-muted">{r.food.serving_size}</p>
                  </div>
                  <div className="text-right">
                    <div className="metric text-sm font-semibold text-ink">
                      {r.food.protein}
                      <span className="text-[0.65rem] text-ink-muted">g P</span>
                    </div>
                    <div className="text-[0.65rem] text-ink-muted">{r.food.calories} kcal</div>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {r.food.tags
                    .filter((t) => TAG_LABEL[t])
                    .slice(0, 3)
                    .map((t) => (
                      <span
                        key={t}
                        className={cn(
                          "rounded-pill px-2 py-0.5 text-[0.65rem] font-medium",
                          goodTags.has(t)
                            ? "bg-brand/12 text-brand"
                            : "bg-attention/12 text-attention",
                        )}
                      >
                        {TAG_LABEL[t]}
                      </span>
                    ))}
                </div>

                {r.reasons.length > 0 && (
                  <p className="text-[0.75rem] leading-relaxed text-ink-secondary">
                    {r.reasons[r.reasons.length === 1 ? 0 : 0]}
                    {r.reasons.length > 1 && ` · ${r.reasons[1]}`}
                  </p>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
