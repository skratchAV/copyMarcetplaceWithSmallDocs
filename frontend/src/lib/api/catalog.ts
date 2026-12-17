import { cache } from "react";
import { getSessionToken } from "@/lib/session";
import { fetchFromApi, requestApi } from "./client";
import type {
  CategoryDetails,
  CategoryNode,
  Listing,
  ListingSummary,
  LocationNode,
  Paginated,
} from "./types";

export async function getCategoryTree(): Promise<CategoryNode[]> {
  const { data } = await fetchFromApi<{ data: CategoryNode[] }>("/categories");
  return data;
}

export async function getCategory(slug: string): Promise<CategoryDetails> {
  const { data } = await fetchFromApi<{ data: CategoryDetails }>(`/categories/${encodeURIComponent(slug)}`);
  return data;
}

export async function getLocationTree(): Promise<LocationNode[]> {
  const { data } = await fetchFromApi<{ data: LocationNode[] }>("/locations");
  return data;
}

/** С токеном бэк добавляет `is_favorite` и, если `sort` не передан, выстраивает выдачу под пользователя. */
export function searchListings(query: URLSearchParams, token?: string | null): Promise<Paginated<ListingSummary>> {
  return requestApi<Paginated<ListingSummary>>("/listings", { query, token });
}

/** Просмотр не засчитывается; с токеном бэк отмечает `is_favorite` и показывает похожие для снятого объявления автора. */
export async function getSimilarListings(id: string): Promise<ListingSummary[]> {
  const token = await getSessionToken();
  const { data } = await requestApi<{ data: ListingSummary[] }>(`/listings/${encodeURIComponent(id)}/similar`, {
    token,
  });
  return data;
}

/**
 * Каждый запрос карточки засчитывается бэком как просмотр, поэтому в пределах рендера — один запрос.
 * С токеном автору просмотр не засчитывается и снятое объявление ему видно.
 */
export const getListing = cache(async (id: string): Promise<Listing> => {
  const token = await getSessionToken();
  const { data } = await requestApi<{ data: Listing }>(`/listings/${encodeURIComponent(id)}`, { token });
  return data;
});
