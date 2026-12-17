"use server";

import { redirect } from "next/navigation";
import { ApiError, requestApi } from "@/lib/api/client";
import type { FormState, Listing, ListingAttributeType } from "@/lib/api/types";
import { formErrorsFrom, UNEXPECTED_ERROR } from "@/lib/apiFormErrors";
import { getSessionToken } from "@/lib/session";

/** Какие характеристики есть у рубрики: по типу понятно, как прочитать значение из формы. */
export type AttributeField = { slug: string; type: ListingAttributeType; is_required: boolean };

const ATTRIBUTE_TYPES = new Set<string>(["select", "number", "text", "boolean"]);
const LOGIN_PATH = `/login?next=${encodeURIComponent("/listings/new")}`;

function isAttributeFieldList(value: unknown): value is AttributeField[] {
  return (
    Array.isArray(value) &&
    value.every(
      (field) =>
        typeof field?.slug === "string" && ATTRIBUTE_TYPES.has(field?.type) && typeof field?.is_required === "boolean",
    )
  );
}

function filledText(formData: FormData, name: string): string | null {
  const value = String(formData.get(name) ?? "").trim();
  return value === "" ? null : value;
}

function attributeValues(formData: FormData, fields: AttributeField[]): Record<string, string | boolean> {
  const values: Record<string, string | boolean> = {};
  for (const { slug, type, is_required } of fields) {
    const name = `attribute.${slug}`;
    if (type === "boolean") {
      // Неотмеченная галочка в форму не попадает: для обязательной характеристики это «нет», для остальных — «не указано».
      const checked = formData.get(name) === "1";
      if (checked || is_required) values[slug] = checked;
      continue;
    }
    const value = filledText(formData, name);
    if (value !== null) values[slug] = value;
  }
  return values;
}

export async function createListing(
  categoryId: number,
  attributeFields: AttributeField[],
  _prev: FormState,
  formData: FormData,
): Promise<FormState> {
  if (!Number.isSafeInteger(categoryId) || categoryId <= 0 || !isAttributeFieldList(attributeFields)) {
    return { errors: { form: [UNEXPECTED_ERROR] } };
  }
  const token = await getSessionToken();
  if (!token) redirect(LOGIN_PATH);

  const values = Object.fromEntries(
    [...formData.entries()].filter(([name, value]) => !name.startsWith("$") && typeof value === "string"),
  ) as Record<string, string>;
  const body = {
    category_id: categoryId,
    location_id: filledText(formData, "location_id"),
    offer_type: filledText(formData, "offer_type"),
    title: filledText(formData, "title"),
    description: filledText(formData, "description"),
    price_type: filledText(formData, "price_type"),
    price: filledText(formData, "price"),
    currency: filledText(formData, "currency"),
    attribute_values: attributeValues(formData, attributeFields),
  };

  let listingId: number | null = null;
  let unauthenticated = false;
  try {
    const { data } = await requestApi<{ data: Listing }>("/listings", { method: "POST", token, body });
    listingId = data.id;
  } catch (error) {
    if (!(error instanceof ApiError && error.isUnauthenticated)) return { errors: formErrorsFrom(error), values };
    unauthenticated = true;
  }
  if (unauthenticated) redirect(LOGIN_PATH);

  redirect(`/listings/${listingId}`);
}
