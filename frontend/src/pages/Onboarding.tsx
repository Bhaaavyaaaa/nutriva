import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import { Logo } from "@/components/ui/Logo";
import { Stepper } from "@/components/ui/Stepper";
import { Field } from "@/components/ui/Field";
import { Textarea } from "@/components/ui/Textarea";
import { OptionCard } from "@/components/ui/OptionCard";
import { Button } from "@/components/ui/Button";
import { FullPageLoader } from "@/components/ui/States";
import { profileService } from "@/services/profile";
import { useAuth } from "@/context/AuthContext";
import type { Accent, Catalog, ProfileInput } from "@/types";

type Num = number | "";

interface FormState {
  age: Num;
  sex: string;
  height_cm: Num;
  weight_kg: Num;
  goal: string;
  activity_level: string;
  dietary_preference: string;
  meals_per_day: Num;
  sleep_hours: Num;
  water_baseline_ml: Num;
  work_pattern: string;
  conditions: string[];
  allergies: string[];
  health_notes: string;
  region: string;
  cuisine: string;
  concern: string;
  concern_note: string;
  dislikes: string;
}

const EMPTY: FormState = {
  age: "",
  sex: "",
  height_cm: "",
  weight_kg: "",
  goal: "",
  activity_level: "",
  dietary_preference: "",
  meals_per_day: 3,
  sleep_hours: 7,
  water_baseline_ml: 2000,
  work_pattern: "desk",
  conditions: [],
  allergies: [],
  health_notes: "",
  region: "",
  cuisine: "no_preference",
  concern: "",
  concern_note: "",
  dislikes: "",
};

const STEP_TITLES = [
  "Basics",
  "Goal & activity",
  "Health conditions",
  "Diet & allergies",
  "Lifestyle",
];

export function Onboarding() {
  const { refreshUser } = useAuth();
  const navigate = useNavigate();

  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [isEdit, setIsEdit] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      const [cat, profile] = await Promise.all([
        profileService.getCatalog(),
        profileService.getProfile(),
      ]);
      setCatalog(cat);
      if (profile) {
        setIsEdit(true);
        setForm({
          age: profile.age,
          sex: profile.sex,
          height_cm: profile.height_cm,
          weight_kg: profile.weight_kg,
          goal: profile.goal,
          activity_level: profile.activity_level,
          dietary_preference: profile.dietary_preference,
          meals_per_day: profile.meals_per_day,
          sleep_hours: profile.sleep_hours,
          water_baseline_ml: profile.water_baseline_ml,
          work_pattern: profile.work_pattern,
          conditions: profile.conditions,
          allergies: profile.allergies,
          health_notes: profile.health_notes ?? "",
          region: profile.region ?? "",
          cuisine: profile.cuisine ?? "no_preference",
          concern: profile.concern ?? "",
          concern_note: profile.concern_note ?? "",
          dislikes: (profile.dislikes ?? []).join(", "),
        });
      }
    })().catch(() => setError("Couldn't load the assessment. Is the backend running?"));
  }, []);

  function set<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function toggle(key: "conditions" | "allergies", value: string) {
    setForm((f) => {
      const list = f[key];
      return {
        ...f,
        [key]: list.includes(value)
          ? list.filter((x) => x !== value)
          : [...list, value],
      };
    });
  }

  const stepValid = useMemo(() => {
    switch (step) {
      case 0:
        return (
          form.age !== "" && !!form.sex && form.height_cm !== "" && form.weight_kg !== ""
        );
      case 1:
        return !!form.goal && !!form.activity_level;
      case 2:
        return true; // conditions optional
      case 3:
        return !!form.dietary_preference; // allergies optional
      case 4:
        return (
          form.meals_per_day !== "" &&
          form.sleep_hours !== "" &&
          form.water_baseline_ml !== "" &&
          !!form.work_pattern
        );
      default:
        return false;
    }
  }, [step, form]);

  const isLast = step === STEP_TITLES.length - 1;

  async function submit() {
    setError(null);
    setSaving(true);
    try {
      const payload: ProfileInput = {
        age: Number(form.age),
        sex: form.sex,
        height_cm: Number(form.height_cm),
        weight_kg: Number(form.weight_kg),
        goal: form.goal,
        activity_level: form.activity_level,
        dietary_preference: form.dietary_preference,
        meals_per_day: Number(form.meals_per_day),
        sleep_hours: Number(form.sleep_hours),
        water_baseline_ml: Number(form.water_baseline_ml),
        work_pattern: form.work_pattern,
        conditions: form.conditions,
        allergies: form.allergies,
        health_notes: form.health_notes.trim() || null,
        region: form.region.trim() || null,
        cuisine: form.cuisine || "no_preference",
        goal_secondary: null,
        concern: form.concern || null,
        concern_note: form.concern_note.trim() || null,
        dislikes: form.dislikes.split(",").map((d) => d.trim()).filter(Boolean),
      };
      await profileService.saveProfile(payload);
      await refreshUser();
      navigate(isEdit ? "/profile" : "/", { replace: true });
    } catch {
      setError("Couldn't save your profile. Please check your entries and retry.");
      setSaving(false);
    }
  }

  if (!catalog) return <FullPageLoader label="Preparing your assessment" />;

  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <Logo />
        {isEdit && (
          <Button variant="ghost" size="sm" onClick={() => navigate("/profile")}>
            Cancel
          </Button>
        )}
      </div>

      <Stepper steps={STEP_TITLES} current={step} />

      <div className="mt-6 flex-1">
        <h1 className="text-xl font-semibold tracking-tight text-ink">
          {stepHeading(step)}
        </h1>
        <p className="mt-1 text-[0.85rem] text-ink-secondary">{stepSub(step)}</p>

        <div className="mt-6">
          {error && (
            <div className="mb-4 rounded-control border border-danger/30 bg-danger/10 px-3 py-2 text-[0.8rem] text-danger">
              {error}
            </div>
          )}

          {step === 0 && (
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                label="Age"
                type="number"
                inputMode="numeric"
                value={form.age}
                onChange={(e) => set("age", e.target.value === "" ? "" : Number(e.target.value))}
                placeholder="e.g. 28"
              />
              <div className="sm:col-span-2">
                <span className="mb-2 block text-[0.8rem] font-medium text-ink-secondary">
                  Sex
                </span>
                <div className="grid grid-cols-3 gap-2">
                  {catalog.sexes.map((o) => (
                    <OptionCard
                      key={o.key}
                      label={o.label}
                      accent="health"
                      selected={form.sex === o.key}
                      onClick={() => set("sex", o.key)}
                    />
                  ))}
                </div>
              </div>
              <Field
                label="Height (cm)"
                type="number"
                inputMode="numeric"
                value={form.height_cm}
                onChange={(e) =>
                  set("height_cm", e.target.value === "" ? "" : Number(e.target.value))
                }
                placeholder="e.g. 170"
              />
              <Field
                label="Weight (kg)"
                type="number"
                inputMode="numeric"
                value={form.weight_kg}
                onChange={(e) =>
                  set("weight_kg", e.target.value === "" ? "" : Number(e.target.value))
                }
                placeholder="e.g. 68"
              />
              <Field
                label="Region (optional)"
                value={form.region}
                onChange={(e) => set("region", e.target.value)}
                placeholder="e.g. Delhi, India"
                className="sm:col-span-2"
              />
            </div>
          )}

          {step === 1 && (
            <div className="space-y-6">
              <ChoiceGroup
                label="What's your primary goal?"
                options={catalog.goals}
                value={form.goal}
                onSelect={(k) => set("goal", k)}
                accent="brand"
              />
              <ChoiceGroup
                label="How active are you day to day?"
                options={catalog.activity_levels}
                value={form.activity_level}
                onSelect={(k) => set("activity_level", k)}
                accent="brand"
              />
              <ChoiceGroup
                label="Preferred cuisine"
                options={catalog.cuisines}
                value={form.cuisine}
                onSelect={(k) => set("cuisine", k)}
                accent="mint"
              />
            </div>
          )}

          {step === 2 && (
            <div className="space-y-6">
              <div className="space-y-2">
                <span className="block text-[0.8rem] font-medium text-ink-secondary">
                  Health conditions <span className="text-ink-muted">(select any, or none)</span>
                </span>
                <div className="grid gap-2 sm:grid-cols-2">
                  {catalog.conditions.map((o) => (
                    <OptionCard
                      key={o.key}
                      label={o.label}
                      accent="health"
                      selected={form.conditions.includes(o.key)}
                      onClick={() => toggle("conditions", o.key)}
                    />
                  ))}
                </div>
              </div>
              <ChoiceGroup
                label="What's your main concern?"
                options={catalog.concerns}
                value={form.concern}
                onSelect={(k) => set("concern", k)}
                accent="brand"
              />
              {form.concern === "other" && (
                <Field
                  label="Tell us more"
                  value={form.concern_note}
                  onChange={(e) => set("concern_note", e.target.value)}
                  placeholder="Your concern (treated as a preference, not a diagnosis)"
                />
              )}
            </div>
          )}

          {step === 3 && (
            <div className="space-y-6">
              <ChoiceGroup
                label="Dietary preference"
                options={catalog.dietary_preferences}
                value={form.dietary_preference}
                onSelect={(k) => set("dietary_preference", k)}
                accent="mint"
              />
              <div>
                <span className="mb-2 block text-[0.8rem] font-medium text-ink-secondary">
                  Allergies &amp; intolerances{" "}
                  <span className="text-ink-muted">(select any)</span>
                </span>
                <div className="grid gap-2 sm:grid-cols-2">
                  {catalog.allergens.map((o) => (
                    <OptionCard
                      key={o.key}
                      label={o.label}
                      accent="danger"
                      selected={form.allergies.includes(o.key)}
                      onClick={() => toggle("allergies", o.key)}
                    />
                  ))}
                </div>
              </div>
              <Field
                label="Foods you dislike or avoid (optional)"
                value={form.dislikes}
                onChange={(e) => set("dislikes", e.target.value)}
                hint="Comma-separated, e.g. paneer, mushroom. These are kept out of your plan."
                placeholder="paneer, mushroom"
              />
            </div>
          )}

          {step === 4 && (
            <div className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-3">
                <Field
                  label="Meals / day"
                  type="number"
                  value={form.meals_per_day}
                  onChange={(e) =>
                    set("meals_per_day", e.target.value === "" ? "" : Number(e.target.value))
                  }
                />
                <Field
                  label="Sleep (hrs)"
                  type="number"
                  value={form.sleep_hours}
                  onChange={(e) =>
                    set("sleep_hours", e.target.value === "" ? "" : Number(e.target.value))
                  }
                />
                <Field
                  label="Water (ml/day)"
                  type="number"
                  value={form.water_baseline_ml}
                  onChange={(e) =>
                    set(
                      "water_baseline_ml",
                      e.target.value === "" ? "" : Number(e.target.value),
                    )
                  }
                />
              </div>
              <ChoiceGroup
                label="Typical day"
                options={catalog.work_patterns}
                value={form.work_pattern}
                onSelect={(k) => set("work_pattern", k)}
                accent="brand"
                cols="grid-cols-2 sm:grid-cols-4"
              />
              <Textarea
                label="Anything else? (optional)"
                value={form.health_notes}
                onChange={(e) => set("health_notes", e.target.value)}
                hint="Food dislikes, routine notes, etc. Don't include private medical details."
                placeholder="e.g. I skip breakfast on workdays."
              />
            </div>
          )}
        </div>
      </div>

      {/* Nav */}
      <div className="mt-8 flex items-center justify-between gap-3 border-t border-line pt-5">
        <Button
          variant="ghost"
          onClick={() => setStep((s) => Math.max(0, s - 1))}
          disabled={step === 0 || saving}
        >
          <ArrowLeft className="h-4 w-4" /> Back
        </Button>

        {isLast ? (
          <Button onClick={submit} loading={saving} disabled={!stepValid}>
            <Check className="h-4 w-4" /> {isEdit ? "Save changes" : "Finish setup"}
          </Button>
        ) : (
          <Button onClick={() => setStep((s) => s + 1)} disabled={!stepValid}>
            Continue <ArrowRight className="h-4 w-4" />
          </Button>
        )}
      </div>
    </div>
  );
}

function ChoiceGroup({
  label,
  options,
  value,
  onSelect,
  accent,
  cols = "sm:grid-cols-2",
}: {
  label: string;
  options: { key: string; label: string }[];
  value: string;
  onSelect: (key: string) => void;
  accent: Accent;
  cols?: string;
}) {
  return (
    <div>
      <span className="mb-2 block text-[0.8rem] font-medium text-ink-secondary">
        {label}
      </span>
      <div className={`grid gap-2 ${cols}`}>
        {options.map((o) => (
          <OptionCard
            key={o.key}
            label={o.label}
            accent={accent}
            selected={value === o.key}
            onClick={() => onSelect(o.key)}
          />
        ))}
      </div>
    </div>
  );
}

function stepHeading(step: number): string {
  return [
    "Let's start with the basics",
    "Your goal & activity",
    "Any health conditions?",
    "Diet & allergies",
    "A little about your lifestyle",
  ][step];
}

function stepSub(step: number): string {
  return [
    "These set your baseline nutrition targets.",
    "This shapes how much energy and protein you need.",
    "Recommendations adapt to what you tell us - nothing is diagnosed.",
    "Allergies become a hard safety filter on every recommendation.",
    "Small signals that help NUTRIVA understand your routine.",
  ][step];
}
