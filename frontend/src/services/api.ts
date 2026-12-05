/**
 * Typed API client.
 *
 * One place owns the base URL, the JWT header, JSON handling, and error shape.
 * The token lives in localStorage for the prototype (documented trade-off in
 * the README). Every call goes through `request`, so auth + errors are uniform.
 */

// Local dev talks to the backend directly; the deployed site calls its own
// /api path, which vercel.json forwards to the Render backend (no CORS needed).
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ??
  (import.meta.env.PROD ? "/api" : "http://localhost:8000/api");
const BASE_URL = API_BASE_URL;

const TOKEN_KEY = "nutriva.token";

export const tokenStore = {
  get: (): string | null => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  auth?: boolean; // attach bearer token (default true)
}

export async function request<T>(
  path: string,
  { method = "GET", body, auth = true }: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";

  if (auth) {
    const token = tokenStore.get();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  let resp: Response;
  try {
    resp = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Is the backend running?");
  }

  if (resp.status === 204) return undefined as T;

  const data = await resp.json().catch(() => null);

  // Expired or invalid session on a protected call: drop the token and send
  // the user to sign in again, instead of leaving every page erroring.
  if (resp.status === 401 && auth && tokenStore.get()) {
    tokenStore.clear();
    if (!window.location.pathname.startsWith("/login")) {
      window.location.assign("/login");
    }
  }

  if (!resp.ok) {
    const raw = data?.detail;
    const detail =
      typeof raw === "string"
        ? raw
        : Array.isArray(raw)
          ? "Please check the values you entered."
          : `Request failed (${resp.status})`;
    throw new ApiError(resp.status, detail);
  }

  return data as T;
}
