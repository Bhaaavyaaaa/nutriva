import { cn } from "@/lib/cn";
import type { Accent } from "@/types";

interface PillProps {
  children: React.ReactNode;
  accent?: Accent | "neutral";
  className?: string;
}

const styles: Record<NonNullable<PillProps["accent"]>, string> = {
  brand: "bg-brand/12 text-brand",
  mint: "bg-mint/12 text-mint",
  health: "bg-health/12 text-health",
  attention: "bg-attention/12 text-attention",
  danger: "bg-danger/12 text-danger",
  neutral: "bg-elevated text-ink-secondary",
};

/** Small status chip - the primary way state is signalled across NUTRIVA. */
export function Pill({ children, accent = "neutral", className }: PillProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-pill px-2.5 py-1 text-[0.72rem] font-medium",
        styles[accent],
        className,
      )}
    >
      {children}
    </span>
  );
}
