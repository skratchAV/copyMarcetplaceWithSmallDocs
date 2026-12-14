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
}

export async function fetchFromApi<T>(path: string, query?: URLSearchParams): Promise<T> {
  const url = new URL(`/api${path}`, API_BASE_URL);
  if (query) url.search = query.toString();

  const response = await fetch(url, {
    headers: { Accept: "application/json", "Accept-Language": CONTENT_LANGUAGE },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.json().catch(() => null));
  }

  return response.json() as Promise<T>;
}
