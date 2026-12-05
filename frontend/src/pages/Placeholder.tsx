import { Construction } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/States";
import { Pill } from "@/components/ui/Pill";

/**
 * Placeholder for areas that become functional in later phases. Kept polished
 * (never a blank screen) so navigation is real and the roadmap is legible.
 */
export function Placeholder({
  title,
  phase,
  summary,
}: {
  title: string;
  phase: number;
  summary: string;
}) {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">{title}</h1>
        <Pill accent="neutral">Phase {phase}</Pill>
      </div>
      <Card>
        <EmptyState
          icon={<Construction className="h-7 w-7" />}
          title={`${title} arrives in Phase ${phase}`}
          description={summary}
        />
      </Card>
    </div>
  );
}
