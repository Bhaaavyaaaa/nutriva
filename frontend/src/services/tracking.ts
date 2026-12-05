import { request } from "@/services/api";
import type { RecommendedFood } from "@/services/nutrition";

export interface NutrientState {
  key: string;
  label: string;
  consumed: number;
  base_target: number;
  recovery_boost: number;
  effective_target: number;
  remaining: number;
  percent: number;
  unit: string;
}

export interface RecoveryAllocation {
  date: string;
  amount: number;
}

export interface ActiveRecovery {
  nutrient: string;
  deficit: number;
  total_allocated: number;
  allocations: RecoveryAllocation[];
  note: string;
  origin_date: string;
}

export interface Dashboard {
  date: string;
  overall_percent: number;
  nutrients: NutrientState[];
  water: NutrientState;
  priority_nutrient: string | null;
  priority_message: string;
  adaptive_recommendation: string;
  why: string;
  ai_generated_why: boolean;
  active_recovery: ActiveRecovery[];
  meals_logged: number;
}

export interface FoodLogEntry {
  id: number;
  food_id: string;
  food_name: string;
  meal: string;
  servings: number;
  grams: number | null;
  serving_size: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  fiber: number;
}

export interface Pattern {
  key: string;
  title: string;
  detail: string;
  accent: string;
}

export interface Insights {
  patterns: Pattern[];
  active_recovery: ActiveRecovery[];
  tracked_days: number;
}

export interface DayNutrient {
  key: string;
  label: string;
  unit: string;
  consumed: number;
  target: number;
  recovery_boost: number;
  remaining: number;
  percent: number;
}

export interface DaySummary {
  date: string;
  nutrients: DayNutrient[];
  water: DayNutrient;
  meals_logged: number;
}

export interface WaterEntry {
  id: number;
  amount_ml: number;
}

export interface RecentFood {
  food: RecommendedFood;
  last_servings: number;
  times: number;
}

export type MealSlot = "breakfast" | "lunch" | "dinner" | "snack";

/** Local calendar date as YYYY-MM-DD (toISOString would use UTC). */
export function isoDate(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(iso: string, n: number): string {
  const d = new Date(iso + "T00:00:00");
  d.setDate(d.getDate() + n);
  return isoDate(d);
}

/** For "today" we let the server use its own date (avoids timezone edge cases). */
const dateParam = (date?: string) =>
  date && date !== isoDate(new Date()) ? date : undefined;

export const trackingService = {
  daySummary: (date?: string) => {
    const d = dateParam(date);
    return request<DaySummary>(`/day-summary${d ? `?date=${d}` : ""}`);
  },
  listWater: (date?: string) => {
    const d = dateParam(date);
    return request<WaterEntry[]>(`/water-log${d ? `?date=${d}` : ""}`);
  },
  deleteWater: (id: number) => request<void>(`/water-log/${id}`, { method: "DELETE" }),
  updateFoodLog: (id: number, changes: { servings?: number; grams?: number; meal?: MealSlot }) =>
    request<FoodLogEntry>(`/food-log/${id}`, { method: "PATCH", body: changes }),
  recentFoods: () => request<RecentFood[]>("/food-log/recent"),
  favorites: () => request<string[]>("/favorites"),
  setFavorite: (foodId: string, on: boolean) =>
    request<void>(`/favorites/${foodId}`, { method: on ? "PUT" : "DELETE" }),
  copyMeal: (fromDate: string, toDate: string, meal?: MealSlot) =>
    request<{ created: FoodLogEntry[]; skipped: number }>("/food-log/copy", {
      method: "POST",
      body: { from_date: fromDate, to_date: toDate, meal: meal ?? null },
    }),
  /** amount is servings, or grams when unit === "g". */
  logFoodOn: (food_id: string, amount: number, unit: "serving" | "g", meal: MealSlot, date?: string) =>
    request<FoodLogEntry>("/food-log", {
      method: "POST",
      body: {
        food_id,
        meal,
        ...(unit === "g" ? { grams: amount } : { servings: amount }),
        ...(dateParam(date) ? { log_date: date } : {}),
      },
    }),
  logWaterOn: (amount_ml: number, date?: string) =>
    request<{ id: number; amount_ml: number }>("/water-log", {
      method: "POST",
      body: { amount_ml, ...(dateParam(date) ? { log_date: date } : {}) },
    }),
  getDashboard: () => request<Dashboard>("/dashboard"),
  getInsights: () => request<Insights>("/insights"),
  listFoodLog: (date?: string) => {
    const d = dateParam(date);
    return request<FoodLogEntry[]>(`/food-log${d ? `?date=${d}` : ""}`);
  },
  logFood: (food_id: string, servings: number, meal: string) =>
    request<FoodLogEntry>("/food-log", {
      method: "POST",
      body: { food_id, servings, meal },
    }),
  deleteFoodLog: (id: number) =>
    request<void>(`/food-log/${id}`, { method: "DELETE" }),
  logWater: (amount_ml: number) =>
    request<{ id: number; amount_ml: number }>("/water-log", {
      method: "POST",
      body: { amount_ml },
    }),
  seedDemo: () => request<{ detail: string }>("/demo/seed", { method: "POST" }),
};
