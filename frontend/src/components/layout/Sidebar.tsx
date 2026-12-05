import { NavLink } from "react-router-dom";
import { LogOut } from "lucide-react";
import { cn } from "@/lib/cn";
import { Logo } from "@/components/ui/Logo";
import { NAV_ITEMS } from "@/components/layout/nav";
import { useAuth } from "@/context/AuthContext";

/** Desktop navigation - a persistent left rail. Hidden on mobile (< lg). */
export function Sidebar() {
  const { user, logout } = useAuth();

  return (
    <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:border-r lg:border-line lg:bg-surface">
      <div className="px-5 py-6">
        <Logo />
      </div>

      <nav className="flex-1 space-y-1 px-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-control px-3 py-2.5 text-sm transition-colors",
                isActive
                  ? "bg-brand/10 font-medium text-brand"
                  : "text-ink-secondary hover:bg-elevated hover:text-ink",
              )
            }
          >
            {({ isActive }) => (
              <>
                <Icon
                  className={cn("h-[18px] w-[18px]", isActive ? "text-brand" : "")}
                  strokeWidth={2}
                />
                {label}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-line p-3">
        <div className="flex items-center gap-3 rounded-control px-3 py-2">
          <div className="grid h-8 w-8 place-items-center rounded-full bg-brand text-[0.8rem] font-semibold text-on-brand">
            {user?.name?.[0]?.toUpperCase() ?? "?"}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[0.8rem] font-medium text-ink">
              {user?.name}
            </div>
            <div className="truncate text-[0.7rem] text-ink-muted">{user?.email}</div>
          </div>
          <button
            onClick={() => void logout()}
            className="rounded-control p-2 text-ink-muted hover:bg-elevated hover:text-danger"
            aria-label="Log out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
