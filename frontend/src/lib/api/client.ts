const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const CONTENT_LANGUAGE = "ru";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly payload: unknown,
  ) {
    super(`API request failed with status ${status}`);
  }

  get isNotFound(): boolean {
    return this.status === 404;
  }

  get isValidationError(): boolean {
    return this.status === 422;
  }

  get isUnauthenticated(): boolean {
    return this.status === 401;
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  query?: URLSearchParams;
  body?: unknown;
  token?: string | null;
};

export async function requestApi<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", query, body, token } = options;
  const url = new URL(`/api${path}`, API_BASE_URL);
  if (query) url.search = query.toString();

  const headers: Record<string, string> = { Accept: "application/json", "Accept-Language": CONTENT_LANGUAGE };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(url, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.json().catch(() => null));
  }
  if (response.status === 204) return undefined as T;

  return response.json() as Promise<T>;
}

export function fetchFromApi<T>(path: string, query?: URLSearchParams): Promise<T> {
  return requestApi<T>(path, { query });
}
