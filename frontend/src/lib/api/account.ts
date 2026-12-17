import { requestApi } from "./client";
import type { OwnListing, Paginated } from "./types";

export function getMyListings(token: string, page: number): Promise<Paginated<OwnListing>> {
  return requestApi<Paginated<OwnListing>>("/me/listings", {
    token,
    query: new URLSearchParams({ page: String(page) }),
  });
}
