"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requestApi } from "@/lib/api/client";
import { safeNextPath } from "@/lib/safeNextPath";
import { getSessionToken } from "@/lib/session";

export async function setFavorite(listingId: number, favorite: boolean, returnPath: string): Promise<void> {
  if (!Number.isSafeInteger(listingId) || listingId <= 0 || typeof favorite !== "boolean" || typeof returnPath !== "string") {
    return;
  }

  const token = await getSessionToken();
  if (!token) redirect(`/login?next=${encodeURIComponent(safeNextPath(returnPath))}`);

  try {
    await requestApi(`/favorites/${listingId}`, { method: favorite ? "PUT" : "DELETE", token });
  } catch {
    // Кнопка сама вернётся к прежнему состоянию, потому что данные страницы не изменились.
    return;
  }

  // Порядок каталога зависит от избранного, поэтому устаревает кэш браузера для всех страниц.
  revalidatePath("/", "layout");
}
