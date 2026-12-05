import { request, tokenStore } from "@/services/api";
import type { AuthResponse, UserPublic } from "@/types";

export const authService = {
  async register(
    name: string,
    email: string,
    password: string,
  ): Promise<AuthResponse> {
    const res = await request<AuthResponse>("/auth/register", {
      method: "POST",
      body: { name, email, password },
      auth: false,
    });
    tokenStore.set(res.access_token);
    return res;
  },

  async login(email: string, password: string): Promise<AuthResponse> {
    const res = await request<AuthResponse>("/auth/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    });
    tokenStore.set(res.access_token);
    return res;
  },

  async me(): Promise<UserPublic> {
    return request<UserPublic>("/auth/me");
  },

  async logout(): Promise<void> {
    try {
      await request("/auth/logout", { method: "POST" });
    } finally {
      tokenStore.clear();
    }
  },
};
