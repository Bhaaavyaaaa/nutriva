import { request, ApiError } from "@/services/api";
import type { Catalog, Profile, ProfileInput } from "@/types";

export const profileService = {
  getCatalog(): Promise<Catalog> {
    return request<Catalog>("/catalog");
  },

  /** Returns the profile, or null if onboarding hasn't happened yet (404). */
  async getProfile(): Promise<Profile | null> {
    try {
      return await request<Profile>("/profile");
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) return null;
      throw err;
    }
  },

  saveProfile(input: ProfileInput): Promise<Profile> {
    return request<Profile>("/profile", { method: "PUT", body: input });
  },
};
