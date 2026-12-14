import { cache } from "react";
import { fetchFromApi } from "./client";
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

export function searchListings(query: URLSearchParams): Promise<Paginated<ListingSummary>> {
  return fetchFromApi<Paginated<ListingSummary>>("/listings", query);
}

/** Каждый запрос карточки засчитывается бэком как просмотр, поэтому в пределах рендера — один запрос. */
export const getListing = cache(async (id: string): Promise<Listing> => {
  const { data } = await fetchFromApi<{ data: Listing }>(`/listings/${encodeURIComponent(id)}`);
  return data;
});
