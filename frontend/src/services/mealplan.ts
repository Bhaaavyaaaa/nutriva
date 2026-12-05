import { request } from "@/services/api";

export interface MealItem {
  id: number;
  food_id: string;
  food_name: string;
  serving_size: string;
  servings: number;
  grams: number | null;
  from_pantry: boolean;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  fiber: number;
}

export interface Meal {
  id: number;
  day_index: number;
  meal_type: string;
  time_label: string;
  name: string;
  reasons: string[];
  items: MealItem[];
  totals: Record<string, number>;
}

export interface MealPlan {
  id: number;
  days: number;
  pantry_first: boolean;
  meals: Meal[];
  day_totals: Record<string, number>;
  targets: Record<string, number>;
  adaptations: string[];
}

export interface SwapOption {
  name: string;
  items: MealItem[];
  totals: Record<string, number>;
  reasons: string[];
}

export interface ShoppingLine {
  name: string;
  serving_size: string;
  total_servings: number;
  have: boolean;
}

export interface ShoppingList {
  already_have: ShoppingLine[];
  need_to_buy: ShoppingLine[];
}

export const mealPlanService = {
  generate: (meal_count: number, days: number, pantry_first: boolean) =>
    request<MealPlan>("/meal-plan/generate", {
      method: "POST",
      body: { meal_count, days, pantry_first },
    }),
  get: () => request<MealPlan>("/meal-plan"),
  updateServings: (mealId: number, itemId: number, servings: number) =>
    request<Meal>(`/meal-plan/meals/${mealId}/items/${itemId}`, {
      method: "PATCH",
      body: { servings },
    }),
  removeItem: (mealId: number, itemId: number) =>
    request<Meal>(`/meal-plan/meals/${mealId}/items/${itemId}`, { method: "DELETE" }),
  swapOptions: (mealId: number) =>
    request<SwapOption[]>(`/meal-plan/meals/${mealId}/swap-options`),
  // Send the option's exact portions so the applied meal matches the preview.
  applySwap: (mealId: number, items: { food_id: string; servings: number }[]) =>
    request<Meal>(`/meal-plan/meals/${mealId}/swap`, { method: "POST", body: items }),
  shoppingList: () => request<ShoppingList>("/meal-plan/shopping-list"),
};
