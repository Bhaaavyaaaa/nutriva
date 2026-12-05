import { cn } from "@/lib/cn";
import type { HTMLAttributes } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** "feature" uses the larger radius for hero surfaces (e.g. Today's State). */
  as?: "card" | "feature";
  /** Adds a subtle left accent bar in a semantic colour. */
  accent?: "brand" | "mint" | "health" | "attention" | "danger";
}

const accentBar: Record<NonNullable<CardProps["accent"]>, string> = {
  brand: "before:bg-brand",
  mint: "before:bg-mint",
  health: "before:bg-health",
  attention: "before:bg-attention",
  danger: "before:bg-danger",
};

export function Card({
  as = "card",
  accent,
  className,
  children,
  ...props
}: CardProps) {
  return (
    <div
      className={cn(
        "relative bg-surface border border-line shadow-card",
        as === "feature" ? "rounded-feature p-6" : "rounded-card p-5",
        accent &&
          "overflow-hidden before:absolute before:inset-y-0 before:left-0 before:w-1",
        accent && accentBar[accent],
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function CardHeader({
  eyebrow,
  title,
  right,
}: {
  eyebrow?: string;
  title: string;
  right?: React.ReactNode;
}) {
  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div>
        {eyebrow && <div className="eyebrow mb-1.5">{eyebrow}</div>}
        <h3 className="text-[0.95rem] font-semibold text-ink">{title}</h3>
      </div>
      {right}
    </div>
  );
}
