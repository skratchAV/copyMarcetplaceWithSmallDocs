import type { ListingAttributeValue, ListingPrice, ListingStatus, OfferType } from "@/lib/api/types";

export const LISTING_STATUS_LABELS: Record<ListingStatus, string> = {
  draft: "Черновик",
  moderation: "На модерации",
  active: "Активно",
  rejected: "Отклонено",
  expired: "Срок истёк",
  sold: "Продано",
};

export const OFFER_TYPE_LABELS: Record<OfferType, string> = {
  sell: "Продаю",
  buy: "Куплю",
  rent_out: "Сдаю",
  rent_in: "Сниму",
  exchange: "Меняю",
  give_away: "Отдаю даром",
};

const CURRENCY_SYMBOLS: Record<string, string> = { MDL: "лей", EUR: "€", USD: "$" };

// "min2" не разбивает четырёхзначные числа: год выпуска 2008, а не «2 008».
const numberFormat = new Intl.NumberFormat("ru-RU", { useGrouping: "min2" });
const dateFormat = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "long", year: "numeric" });

export function formatPrice(price: ListingPrice): string {
  if (price.type === "free") return "Бесплатно";
  if (price.amount === null) return "Договорная";

  const amount = `${numberFormat.format(price.amount)} ${CURRENCY_SYMBOLS[price.currency ?? ""] ?? price.currency ?? ""}`.trim();
  return price.type === "negotiable" ? `${amount}, торг` : amount;
}

const listingsPluralRules = new Intl.PluralRules("ru-RU");
const LISTINGS_WORD: Partial<Record<Intl.LDMLPluralRule, string>> = {
  one: "объявление",
  few: "объявления",
  many: "объявлений",
};

export function formatListingsCount(count: number): string {
  const word = LISTINGS_WORD[listingsPluralRules.select(count)] ?? "объявления";
  return `${numberFormat.format(count)} ${word}`;
}

export function formatDate(isoDate: string | null): string {
  return isoDate ? dateFormat.format(new Date(isoDate)) : "";
}

export function formatAttributeValue(attribute: ListingAttributeValue): string {
  if (attribute.value === null) return "—";
  if (typeof attribute.value === "boolean") return attribute.value ? "Да" : "Нет";

  const value = typeof attribute.value === "number" ? numberFormat.format(attribute.value) : attribute.value;
  return attribute.unit ? `${value} ${attribute.unit}` : value;
}
