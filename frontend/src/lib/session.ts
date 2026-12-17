import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { cache } from "react";
import { ApiError, requestApi } from "@/lib/api/client";
import type { CurrentUser } from "@/lib/api/types";

export const SESSION_COOKIE = "session_token";
const SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 30;

/** Docker-образ работает в production, но по обычному HTTP браузер отбросил бы Secure-cookie: `SESSION_COOKIE_SECURE=false` это отключает. */
function isSessionCookieSecure(): boolean {
  const override = process.env.SESSION_COOKIE_SECURE;
  if (override === "true" || override === "false") return override === "true";
  return process.env.NODE_ENV === "production";
}

export async function getSessionToken(): Promise<string | null> {
  return (await cookies()).get(SESSION_COOKIE)?.value ?? null;
}

export async function saveSessionToken(token: string): Promise<void> {
  (await cookies()).set(SESSION_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: isSessionCookieSecure(),
    path: "/",
    maxAge: SESSION_MAX_AGE_SECONDS,
  });
}

export async function clearSessionToken(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
}

export const getViewer = cache(async (): Promise<CurrentUser | null> => {
  const token = await getSessionToken();
  if (!token) return null;

  try {
    const { data } = await requestApi<{ data: CurrentUser }>("/me", { token });
    return data;
  } catch (error) {
    // Токен могли удалить на бэке: cookie из серверного компонента не очистить, поэтому просто считаем гостем.
    if (error instanceof ApiError && error.isUnauthenticated) return null;
    throw error;
  }
});

export async function requireViewer(nextPath: string): Promise<{ viewer: CurrentUser; token: string }> {
  const [viewer, token] = await Promise.all([getViewer(), getSessionToken()]);
  if (!viewer || !token) redirect(`/login?next=${encodeURIComponent(nextPath)}`);
  return { viewer, token };
}
