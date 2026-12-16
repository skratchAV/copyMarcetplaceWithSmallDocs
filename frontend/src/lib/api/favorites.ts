import { requestApi } from "./client";
import type { ListingSummary, Paginated } from "./types";

export function getFavorites(token: string, page: number): Promise<Paginated<ListingSummary>> {
  return requestApi<Paginated<ListingSummary>>("/favorites", {
    token,
    query: new URLSearchParams({ page: String(page) }),
  });
}
