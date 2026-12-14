const BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api/v1"
).replace(/\/$/, "");

interface Envelope<T> {
  success: boolean;
  data: T | null;
  error: { code: string; message: string; details: unknown[] | null } | null;
}

export class ApiError extends Error {
  code: string;
  status: number;
  details: unknown[] | null;

  constructor(message: string, code: string, status: number, details: unknown[] | null = null) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

type TokenGetter = (forceRefresh?: boolean) => Promise<string | null>;
let tokenGetter: TokenGetter | null = null;

/** The auth provider registers a function that returns the current Firebase ID token. */
export function registerTokenGetter(getter: TokenGetter | null) {
  tokenGetter = getter;
}

async function getToken(forceRefresh = false): Promise<string | null> {
  if (!tokenGetter) return null;
  try {
    return await tokenGetter(forceRefresh);
  } catch {
    return null; // No token available: the request goes out without one.
  }
}

type Params = Record<string, string | number | boolean | undefined>;

async function request<T>(
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
  path: string,
  options: { params?: Params; body?: unknown } = {}
): Promise<T> {
  const url = new URL(`${BASE_URL}${path}`);
  if (options.params) {
    for (const [key, value] of Object.entries(options.params)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }

  async function send(token: string | null): Promise<Response> {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    if (token) headers.Authorization = `Bearer ${token}`;

    try {
      return await fetch(url, {
        method,
        headers,
        body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
        cache: "no-store",
      });
    } catch {
      throw new ApiError(
        "Can't reach the Axiom server. Make sure the backend is running.",
        "network_error",
        0
      );
    }
  }

  const token = await getToken();
  let res = await send(token);

  // The token may have just expired: refresh it once and try again.
  if (res.status === 401 && token) {
    const fresh = await getToken(true);
    if (fresh && fresh !== token) res = await send(fresh);
  }

  let body: Envelope<T> | null = null;
  try {
    body = (await res.json()) as Envelope<T>;
  } catch {
    // response was not JSON
  }

  if (!res.ok || !body || !body.success) {
    throw new ApiError(
      body?.error?.message ?? `Request failed (${res.status})`,
      body?.error?.code ?? "request_failed",
      res.status,
      body?.error?.details ?? null
    );
  }

  return body.data as T;
}

export function apiGet<T>(path: string, params?: Params): Promise<T> {
  return request<T>("GET", path, { params });
}

export function apiPost<T>(path: string, body?: unknown): Promise<T> {
  return request<T>("POST", path, { body });
}

export function apiPatch<T>(path: string, body?: unknown): Promise<T> {
  return request<T>("PATCH", path, { body });
}

export function apiPut<T>(path: string, body?: unknown): Promise<T> {
  return request<T>("PUT", path, { body });
}

export function apiDelete<T>(path: string): Promise<T> {
  return request<T>("DELETE", path);
}
