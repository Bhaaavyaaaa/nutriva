import { request } from "@/services/api";

export interface NutritionTargets {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  water_ml: number;
  bmr: number;
  tdee: number;
  rationale: Record<string, string>;
}

export interface RecommendedFood {
  id: string;
  name: string;
  calories: number;
  protein: number;
  carbohydrates: number;
  fat: number;
  fiber: number;
  serving_size: string;
  serving_grams: number;
  dietary_type: string;
  allergens: string[];
  tags: string[];
}

export interface Recommendation {
  food: RecommendedFood;
  score: number;
  reasons: string[];
  safe: boolean;
}

export interface RecommendationsResponse {
  dietary_preference: string;
  excluded_allergens: string[];
  considered_conditions: string[];
  total_candidates: number;
  safe_candidates: number;
  recommendations: Recommendation[];
}

export const nutritionService = {
  getTargets: () => request<NutritionTargets>("/nutrition/targets"),
  getRecommendations: () =>
    request<RecommendationsResponse>("/nutrition/recommendations"),
  listFoods: () => request<RecommendedFood[]>("/nutrition/foods"),
};
