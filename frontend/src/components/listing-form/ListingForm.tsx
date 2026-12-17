"use client";

import { useActionState, useState } from "react";
import { FormField, invalidProps } from "@/components/form/FormField";
import styles from "@/components/form/Form.module.css";
import { type AttributeField, createListing } from "@/lib/actions/listings";
import type { CategoryDetails, FormState, ListingAttribute, OfferType, PriceType } from "@/lib/api/types";
import type { TreeChoice } from "@/lib/categoryTree";
import { OFFER_TYPE_LABELS } from "@/lib/format";

const INITIAL_STATE: FormState = { errors: {} };
const PRICE_TYPE_LABELS: Record<PriceType, string> = { fixed: "Фиксированная", negotiable: "Договорная", free: "Бесплатно" };
const CURRENCIES = ["MDL", "EUR", "USD"] as const;

type ListingFormProps = { category: CategoryDetails; locations: TreeChoice[] };

export function ListingForm({ category, locations }: ListingFormProps) {
  const attributeFields: AttributeField[] = category.listing_attributes.map(({ slug, type, is_required }) => ({
    slug,
    type,
    is_required: is_required ?? false,
  }));
  const [state, formAction, pending] = useActionState(
    createListing.bind(null, category.id, attributeFields),
    INITIAL_STATE,
  );
  const values = state.values ?? {};
  const { errors } = state;
  const [priceType, setPriceType] = useState<PriceType>((values.price_type as PriceType) || "fixed");

  return (
    <form action={formAction} className={styles.form}>
      {Object.keys(errors).length > 0 && (
        <div className={styles.formError} role="alert">
          {errors.form?.[0] ?? "Проверьте поля, отмеченные ниже"}
        </div>
      )}

      <div className={styles.row}>
        <FormField controlId="offer_type" label="Тип объявления" errors={errors.offer_type}>
          <select
            id="offer_type"
            name="offer_type"
            className={styles.control}
            defaultValue={values.offer_type ?? "sell"}
            {...invalidProps("offer_type", errors.offer_type)}
          >
            {(Object.keys(OFFER_TYPE_LABELS) as OfferType[]).map((offerType) => (
              <option key={offerType} value={offerType}>
                {OFFER_TYPE_LABELS[offerType]}
              </option>
            ))}
          </select>
        </FormField>
        <FormField controlId="location_id" label="Местоположение" errors={errors.location_id}>
          <select
            id="location_id"
            name="location_id"
            className={styles.control}
            defaultValue={values.location_id ?? ""}
            required
            {...invalidProps("location_id", errors.location_id)}
          >
            <option value="" disabled>
              Выберите
            </option>
            {locations.map((location) => (
              <option key={location.value} value={location.value}>
                {location.label}
              </option>
            ))}
          </select>
        </FormField>
      </div>

      <FormField controlId="title" label="Заголовок" hint="До 120 символов" errors={errors.title}>
        <input
          id="title"
          name="title"
          className={styles.control}
          maxLength={120}
          defaultValue={values.title}
          required
          {...invalidProps("title", errors.title)}
        />
      </FormField>
      <FormField controlId="description" label="Описание" hint="До 5000 символов" errors={errors.description}>
        <textarea
          id="description"
          name="description"
          className={styles.control}
          maxLength={5000}
          defaultValue={values.description}
          required
          {...invalidProps("description", errors.description)}
        />
      </FormField>

      <div className={styles.row}>
        <FormField controlId="price_type" label="Цена" errors={errors.price_type}>
          <select
            id="price_type"
            name="price_type"
            className={styles.control}
            value={priceType}
            onChange={(event) => setPriceType(event.target.value as PriceType)}
          >
            {(Object.keys(PRICE_TYPE_LABELS) as PriceType[]).map((type) => (
              <option key={type} value={type}>
                {PRICE_TYPE_LABELS[type]}
              </option>
            ))}
          </select>
        </FormField>
        {priceType !== "free" && (
          <>
            <FormField controlId="price" label="Сумма" errors={errors.price}>
              <input
                id="price"
                name="price"
                type="number"
                min={0}
                step={1}
                inputMode="numeric"
                className={styles.control}
                defaultValue={values.price}
                required
                {...invalidProps("price", errors.price)}
              />
            </FormField>
            <FormField controlId="currency" label="Валюта" errors={errors.currency}>
              <select
                id="currency"
                name="currency"
                className={styles.control}
                defaultValue={values.currency ?? "MDL"}
                {...invalidProps("currency", errors.currency)}
              >
                {CURRENCIES.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </FormField>
          </>
        )}
      </div>

      {category.listing_attributes.length > 0 && (
        <fieldset className={styles.fieldset}>
          <legend className={styles.legend}>Характеристики</legend>
          <div className={styles.row}>
            {category.listing_attributes.map((attribute) => (
              <AttributeInput
                key={attribute.slug}
                attribute={attribute}
                value={values[`attribute.${attribute.slug}`]}
                errors={errors[`attribute_values.${attribute.slug}`]}
              />
            ))}
          </div>
        </fieldset>
      )}

      <button type="submit" className={styles.submit} disabled={pending}>
        Опубликовать
      </button>
    </form>
  );
}

type AttributeInputProps = { attribute: ListingAttribute; value?: string; errors?: string[] };

function AttributeInput({ attribute, value, errors }: AttributeInputProps) {
  const id = `attribute-${attribute.slug}`;
  const name = `attribute.${attribute.slug}`;
  const required = attribute.is_required ?? false;
  const label = attribute.unit ? `${attribute.name}, ${attribute.unit}` : attribute.name;
  const fieldLabel = required ? `${label} *` : label;

  if (attribute.type === "boolean") {
    return (
      <div className={styles.field}>
        <label className={styles.checkbox}>
          <input id={id} name={name} type="checkbox" value="1" defaultChecked={value === "1"} {...invalidProps(id, errors)} />
          {label}
        </label>
        {errors?.map((message) => (
          <p key={message} id={`${id}-error`} className={styles.error}>
            {message}
          </p>
        ))}
      </div>
    );
  }

  return (
    <FormField controlId={id} label={fieldLabel} errors={errors}>
      {attribute.type === "select" ? (
        <select
          id={id}
          name={name}
          className={styles.control}
          defaultValue={value ?? ""}
          required={required}
          {...invalidProps(id, errors)}
        >
          <option value="">Не указано</option>
          {attribute.options.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          id={id}
          name={name}
          type={attribute.type === "number" ? "number" : "text"}
          min={attribute.type === "number" ? 0 : undefined}
          step={attribute.type === "number" ? "any" : undefined}
          maxLength={attribute.type === "text" ? 255 : undefined}
          className={styles.control}
          defaultValue={value}
          required={required}
          {...invalidProps(id, errors)}
        />
      )}
    </FormField>
  );
}
