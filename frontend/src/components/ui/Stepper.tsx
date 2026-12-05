import { cn } from "@/lib/cn";

/** Slim step-progress indicator for the onboarding wizard. */
export function Stepper({
  steps,
  current,
}: {
  steps: string[];
  current: number;
}) {
  return (
    <div>
      <div className="flex items-center gap-1.5">
        {steps.map((_, i) => (
          <div
            key={i}
            className={cn(
              "h-1 flex-1 rounded-pill transition-colors",
              i <= current ? "bg-brand" : "bg-line-strong",
            )}
          />
        ))}
      </div>
      <div className="mt-2 flex items-center justify-between">
        <span className="eyebrow">
          Step {current + 1} of {steps.length}
        </span>
        <span className="text-[0.72rem] text-ink-secondary">{steps[current]}</span>
      </div>
    </div>
  );
}
