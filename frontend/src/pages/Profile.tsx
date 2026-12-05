import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Pencil, ShieldAlert, FileText, Target } from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Pill } from "@/components/ui/Pill";
import { Button } from "@/components/ui/Button";
import { FullPageLoader, EmptyState } from "@/components/ui/States";
import { profileService } from "@/services/profile";
import type { Catalog, Profile as ProfileT } from "@/types";

/** Turn a catalog list into a key→label lookup. */
function lookup(list: { key: string; label: string }[]) {
  return Object.fromEntries(list.map((o) => [o.key, o.label]));
}

export function Profile() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ProfileT | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const [p, c] = await Promise.all([
        profileService.getProfile(),
        profileService.getCatalog(),
      ]);
      setProfile(p);
      setCatalog(c);
      setLoading(false);
    })().catch(() => setLoading(false));
  }, []);

  if (loading) return <FullPageLoader label="Loading profile" />;

  if (!profile || !catalog) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Health Profile</h1>
        <Card>
          <EmptyState
            title="No profile yet"
            description="Complete the quick assessment so NUTRIVA can build your targets."
          />
          <div className="mt-4 flex justify-center">
            <Button onClick={() => navigate("/onboarding")}>Start assessment</Button>
          </div>
        </Card>
      </div>
    );
  }

  const L = {
    sex: lookup(catalog.sexes),
    goal: lookup(catalog.goals),
    activity: lookup(catalog.activity_levels),
    diet: lookup(catalog.dietary_preferences),
    work: lookup(catalog.work_patterns),
    condition: lookup(catalog.conditions),
    allergen: lookup(catalog.allergens),
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Health Profile</h1>
        <Button variant="secondary" size="sm" onClick={() => navigate("/onboarding")}>
          <Pencil className="h-3.5 w-3.5" /> Edit
        </Button>
      </div>

      <p className="text-[0.8rem] text-ink-secondary">
        This profile influences your nutrition recommendations. It is not a diagnosis.
      </p>

      <div className="flex flex-wrap gap-2">
        <Link to="/report">
          <Button variant="secondary" size="sm">
            <FileText className="h-3.5 w-3.5 text-health" /> Medical Report
          </Button>
        </Link>
        <Link to="/targets">
          <Button variant="ghost" size="sm">
            <Target className="h-3.5 w-3.5" /> Nutrition targets &amp; suggestions
          </Button>
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card accent="health">
          <CardHeader eyebrow="Basics" title="About you" />
          <Rows
            rows={[
              ["Age", `${profile.age}`],
              ["Sex", L.sex[profile.sex] ?? profile.sex],
              ["Height", `${profile.height_cm} cm`],
              ["Weight", `${profile.weight_kg} kg`],
            ]}
          />
        </Card>

        <Card accent="brand">
          <CardHeader eyebrow="Goal & activity" title="What you're working toward" />
          <Rows
            rows={[
              ["Goal", L.goal[profile.goal] ?? profile.goal],
              ["Activity", L.activity[profile.activity_level] ?? profile.activity_level],
            ]}
          />
        </Card>

        <Card accent="mint">
          <CardHeader eyebrow="Diet" title="Dietary preference" />
          <Pill accent="mint">{L.diet[profile.dietary_preference] ?? profile.dietary_preference}</Pill>
          {profile.health_notes && (
            <p className="mt-3 text-[0.82rem] text-ink-secondary">
              “{profile.health_notes}”
            </p>
          )}
        </Card>

        <Card accent="health">
          <CardHeader eyebrow="Lifestyle" title="Your routine" />
          <Rows
            rows={[
              ["Meals / day", `${profile.meals_per_day}`],
              ["Sleep", `${profile.sleep_hours} hrs`],
              ["Water baseline", `${profile.water_baseline_ml} ml`],
              ["Typical day", L.work[profile.work_pattern] ?? profile.work_pattern],
            ]}
          />
        </Card>
      </div>

      <Card>
        <CardHeader eyebrow="Conditions" title="Health conditions considered" />
        {profile.conditions.length ? (
          <div className="flex flex-wrap gap-2">
            {profile.conditions.map((c) => (
              <Pill key={c} accent="health">
                {L.condition[c] ?? c}
              </Pill>
            ))}
          </div>
        ) : (
          <p className="text-sm text-ink-muted">None selected.</p>
        )}
      </Card>

      <Card accent="danger">
        <CardHeader
          eyebrow="Safety"
          title="Allergies - always excluded from recommendations"
          right={<ShieldAlert className="h-4 w-4 text-danger" />}
        />
        {profile.allergies.length ? (
          <div className="flex flex-wrap gap-2">
            {profile.allergies.map((a) => (
              <Pill key={a} accent="danger">
                {L.allergen[a] ?? a}
              </Pill>
            ))}
          </div>
        ) : (
          <p className="text-sm text-ink-muted">No allergies recorded.</p>
        )}
      </Card>
    </div>
  );
}

function Rows({ rows }: { rows: [string, string][] }) {
  return (
    <dl className="space-y-2.5">
      {rows.map(([k, v]) => (
        <div key={k} className="flex items-center justify-between gap-4">
          <dt className="text-[0.82rem] text-ink-muted">{k}</dt>
          <dd className="metric text-sm font-medium text-ink">{v}</dd>
        </div>
      ))}
    </dl>
  );
}
