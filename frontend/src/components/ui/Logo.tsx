import { useId } from "react";
import { cn } from "@/lib/cn";

/**
 * NUTRIVA logo lockup.
 *
 * This is a faithful in-brand rendering (lime "N" mark + wordmark) so the app
 * is complete out of the box. To use the official asset instead, drop the PNG
 * into src/assets/ and swap the <Mark/> below for an <img>. Do not distort it.
 */

function Mark({ className }: { className?: string }) {
  // Unique gradient id per instance: the sidebar logo is display:none on
  // mobile, and a shared id made the mobile header's logo lose its colour.
  const gid = "nv-mark-" + useId().replace(/[^a-zA-Z0-9-]/g, "");
  return (
    <svg
      viewBox="0 0 48 48"
      className={className}
      role="img"
      aria-label="NUTRIVA"
      fill="none"
    >
      <defs>
        <linearGradient id={gid} x1="8" y1="40" x2="40" y2="8" gradientUnits="userSpaceOnUse">
          <stop stopColor="var(--color-mint)" />
          <stop offset="0.55" stopColor="var(--color-brand)" />
          <stop offset="1" stopColor="var(--color-health)" />
        </linearGradient>
      </defs>
      {/* Stylised N */}
      <path
        d="M11 37V13.5c0-1 1.3-1.5 2-.7L34 34.5V11"
        stroke={`url(#${gid})`}
        strokeWidth="5.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Leaf accent */}
      <path
        d="M34 11c3.6 0 6.5 2.9 6.5 6.5C36.9 17.5 34 14.6 34 11Z"
        fill="var(--color-brand)"
      />
    </svg>
  );
}

interface LogoProps {
  /** "full" = mark + wordmark, "mark" = icon only */
  variant?: "full" | "mark";
  className?: string;
  showTagline?: boolean;
}

export function Logo({ variant = "full", className, showTagline = false }: LogoProps) {
  if (variant === "mark") {
    return <Mark className={cn("h-8 w-8", className)} />;
  }
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <Mark className="h-8 w-8 shrink-0" />
      <div className="leading-none">
        <div className="text-[1.15rem] font-semibold tracking-[0.14em] text-ink">
          NUTRIVA
        </div>
        {showTagline && (
          <div className="mt-1 text-[0.7rem] tracking-wide text-ink-secondary">
            Nutrition that <span className="text-brand">adapts</span> to you.
          </div>
        )}
      </div>
    </div>
  );
}
