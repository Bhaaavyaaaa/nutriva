import {
  LayoutDashboard,
  HeartPulse,
  UtensilsCrossed,
  ClipboardList,
  Sparkles,
  Package,
  type LucideIcon,
} from "lucide-react";
import type { Accent } from "@/types";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  accent: Accent;
}

/**
 * The six focused areas (V2 spec §31). Medical Report + nutrition targets are
 * reachable from within My Health, keeping the primary nav clean on mobile.
 */
export const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Home", icon: LayoutDashboard, accent: "brand" },
  { to: "/profile", label: "My Health", icon: HeartPulse, accent: "health" },
  { to: "/plan", label: "My Plan", icon: UtensilsCrossed, accent: "mint" },
  { to: "/tracker", label: "Track", icon: ClipboardList, accent: "mint" },
  { to: "/insights", label: "Insights", icon: Sparkles, accent: "brand" },
  { to: "/pantry", label: "Pantry", icon: Package, accent: "mint" },
];
