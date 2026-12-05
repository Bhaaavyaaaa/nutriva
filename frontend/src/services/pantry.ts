import { request } from "@/services/api";

export interface PantryItem {
  id: number;
  name: string;
  quantity: number | null;
  unit: string;
  food_id: string | null;
  matched: boolean;
}

export const pantryService = {
  list: () => request<PantryItem[]>("/pantry"),
  add: (name: string, quantity: number | null, unit: string) =>
    request<PantryItem>("/pantry", { method: "POST", body: { name, quantity, unit } }),
  update: (id: number, body: Partial<{ name: string; quantity: number | null; unit: string }>) =>
    request<PantryItem>(`/pantry/${id}`, { method: "PUT", body }),
  remove: (id: number) => request<void>(`/pantry/${id}`, { method: "DELETE" }),
};
