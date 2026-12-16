"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { ApiError, requestApi } from "@/lib/api/client";
import { safeNextPath } from "@/lib/safeNextPath";
import { getSessionToken } from "@/lib/session";

export type SetFavoriteResult = { ok: true } | { ok: false; error: string };

const UPDATE_FAILED: SetFavoriteResult = { ok: false, error: "Не удалось обновить избранное" };

export async function setFavorite(listingId: number, favorite: boolean, returnPath: string): Promise<SetFavoriteResult> {
  if (!Number.isSafeInteger(listingId) || listingId <= 0 || typeof favorite !== "boolean" || typeof returnPath !== "string") {
    return UPDATE_FAILED;
  }

  const loginPath = `/login?next=${encodeURIComponent(safeNextPath(returnPath))}`;
  const token = await getSessionToken();
  if (!token) redirect(loginPath);

  let unauthenticated = false;
  try {
    await requestApi(`/favorites/${listingId}`, { method: favorite ? "PUT" : "DELETE", token });
  } catch (error) {
    if (!(error instanceof ApiError && error.isUnauthenticated)) return UPDATE_FAILED;
    unauthenticated = true;
  }
  // redirect бросает исключение, поэтому вызывается вне try, иначе catch его проглотил бы.
  if (unauthenticated) redirect(loginPath);

  // Порядок каталога зависит от избранного, поэтому устаревает кэш браузера для всех страниц.
  revalidatePath("/", "layout");
  return { ok: true };
}
