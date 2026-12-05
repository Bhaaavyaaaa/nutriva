import { NavLink } from "react-router-dom";
import { cn } from "@/lib/cn";
import { NAV_ITEMS } from "@/components/layout/nav";

// Short labels so six items breathe on a phone bar (recomposed, not shrunk).
const SHORT: Record<string, string> = {
  "/": "Home",
  "/profile": "Health",
  "/plan": "Plan",
  "/tracker": "Track",
  "/insights": "Insights",
  "/pantry": "Pantry",
};

/** Mobile navigation - a fixed bottom bar. Hidden on desktop (lg+). */
export function BottomNav() {
  return (
    <nav
      className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-surface/95 backdrop-blur lg:hidden"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
    >
      <div className="mx-auto flex max-w-lg items-stretch">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            aria-label={label}
            className={({ isActive }) =>
              cn(
                "flex flex-1 flex-col items-center gap-1 py-2.5 text-[0.62rem] transition-colors",
                isActive ? "text-brand" : "text-ink-muted hover:text-ink-secondary",
              )
            }
          >
            <Icon className="h-[19px] w-[19px]" strokeWidth={2} />
            <span>{SHORT[to]}</span>
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
