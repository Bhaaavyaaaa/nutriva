/** Shared API types. Kept in sync with the backend Pydantic schemas. */

export interface UserPublic {
  id: number;
  name: string;
  email: string;
  onboarding_complete: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

/** Semantic accent used to colour status across the UI (maps to CSS tokens). */
export type Accent = "brand" | "mint" | "health" | "attention" | "danger";

export interface Option {
  key: string;
  label: string;
}

export interface Catalog {
  sexes: Option[];
  goals: Option[];
  activity_levels: Option[];
  dietary_preferences: Option[];
  work_patterns: Option[];
  conditions: Option[];
  allergens: Option[];
  cuisines: Option[];
  concerns: Option[];
}

export interface Profile {
  age: number;
  sex: string;
  height_cm: number;
  weight_kg: number;
  goal: string;
  activity_level: string;
  dietary_preference: string;
  meals_per_day: number;
  sleep_hours: number;
  water_baseline_ml: number;
  work_pattern: string;
  conditions: string[];
  allergies: string[];
  health_notes: string | null;
  region: string | null;
  cuisine: string;
  goal_secondary: string | null;
  concern: string | null;
  concern_note: string | null;
  dislikes: string[];
  onboarding_complete: boolean;
}

/** Shape submitted by the onboarding form (profile minus server-set fields). */
export type ProfileInput = Omit<Profile, "onboarding_complete">;
