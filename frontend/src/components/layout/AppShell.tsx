import { Outlet } from "react-router-dom";
import { Sidebar } from "@/components/layout/Sidebar";
import { BottomNav } from "@/components/layout/BottomNav";
import { Logo } from "@/components/ui/Logo";

/**
 * App shell. Desktop = left sidebar + content. Mobile = top bar + content +
 * fixed bottom nav. The layout is recomposed per breakpoint, not merely scaled.
 */
export function AppShell() {
  return (
    <div className="flex min-h-dvh">
      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile top bar */}
        <header className="flex items-center justify-between border-b border-line bg-surface px-4 py-3 lg:hidden">
          <Logo />
        </header>

        {/* Content. Bottom padding on mobile clears the fixed nav. */}
        <main className="flex-1 px-4 pb-24 pt-5 sm:px-6 lg:px-8 lg:pb-8 lg:pt-8">
          <div className="mx-auto w-full max-w-5xl">
            <Outlet />
          </div>
        </main>

        <BottomNav />
      </div>
    </div>
  );
}
