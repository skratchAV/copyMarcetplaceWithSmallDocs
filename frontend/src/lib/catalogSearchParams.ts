import type { Currency } from "@/lib/api/types";

export type PageSearchParams = Record<string, string | string[] | undefined>;

export const LISTINGS_PER_PAGE = 24;

const FALLBACK_CURRENCY: Currency = "MDL";
const FORWARDED_PARAMS = ["q", "location", "offer_type", "price_min", "price_max", "sort", "page"];
const ATTRIBUTE_FILTER_PREFIX = "filters[";

export function attributeFilterName(slug: string, part?: "min" | "max" | "options"): string {
  const base = `${ATTRIBUTE_FILTER_PREFIX}${slug}]`;
  if (part === "options") return `${base}[]`;
  return part ? `${base}[${part}]` : base;
}

export function readParam(searchParams: PageSearchParams, name: string): string {
  const value = searchParams[name];
  return (Array.isArray(value) ? value[0] : value) ?? "";
}

export function readParamList(searchParams: PageSearchParams, name: string): string[] {
  const value = searchParams[name];
  if (value === undefined) return [];
  return Array.isArray(value) ? value : [value];
}

/** Бэк сравнивает цены только внутри одной валюты и без неё отвечает 422 на диапазон или сортировку по цене. */
export function resolveCurrency(searchParams: PageSearchParams): string {
  const chosen = readParam(searchParams, "currency");
  if (chosen) return chosen;

  const needsCurrency =
    readParam(searchParams, "price_min") !== "" ||
    readParam(searchParams, "price_max") !== "" ||
    readParam(searchParams, "sort").startsWith("price_");

  return needsCurrency ? FALLBACK_CURRENCY : "";
}

/** Пустые поля формы фильтров отбрасываются, чтобы не превращаться в условия поиска. */
export function buildListingsApiQuery(searchParams: PageSearchParams, categorySlug?: string): URLSearchParams {
  const query = new URLSearchParams();

  for (const [name, value] of Object.entries(searchParams)) {
    if (!FORWARDED_PARAMS.includes(name) && !name.startsWith(ATTRIBUTE_FILTER_PREFIX)) continue;

    for (const item of Array.isArray(value) ? value : [value]) {
      if (item) query.append(name, item);
    }
  }

  const currency = resolveCurrency(searchParams);
  if (currency) query.set("currency", currency);
  if (categorySlug) query.set("category", categorySlug);
  query.set("per_page", String(LISTINGS_PER_PAGE));

  return query;
}

export function hrefWithPage(path: string, searchParams: PageSearchParams, page: number): string {
  const query = new URLSearchParams();

  for (const [name, value] of Object.entries(searchParams)) {
    if (name === "page") continue;
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item) query.append(name, item);
    }
  }

  if (page > 1) query.set("page", String(page));
  const queryString = query.toString();
  return queryString ? `${path}?${queryString}` : path;
}
