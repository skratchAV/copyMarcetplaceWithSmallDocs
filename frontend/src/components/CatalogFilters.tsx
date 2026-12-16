"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import type { ListingAttribute, LocationNode } from "@/lib/api/types";
import {
  attributeFilterName,
  readParam,
  readParamList,
  resolveCurrency,
  type PageSearchParams,
} from "@/lib/catalogSearchParams";
import { OFFER_TYPE_LABELS } from "@/lib/format";
import styles from "./CatalogFilters.module.css";

// Пустое значение — «по умолчанию»: параметр не уходит на бэк, и тот сам решает, нужен ли персональный порядок.
const SORT_LABELS = { "": "По умолчанию", newest: "Новые", price_asc: "Сначала дешёвые", price_desc: "Сначала дорогие" };
const CURRENCIES = ["MDL", "EUR", "USD"];

type CatalogFiltersProps = {
  action: string;
  attributes: ListingAttribute[];
  locations: LocationNode[];
  searchParams: PageSearchParams;
};

/**
 * Фильтры живут в адресе страницы: ссылку с ними можно сохранить и отправить.
 * Без JS форма отправится обычным GET, с JS — без пустых полей, чтобы адрес оставался коротким.
 */
export function CatalogFilters({ action, attributes, locations, searchParams }: CatalogFiltersProps) {
  const router = useRouter();

  const applyFilters = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const query = new URLSearchParams();
    for (const [name, value] of new FormData(event.currentTarget)) {
      if (typeof value === "string" && value !== "") query.append(name, value);
    }
    router.push(query.size > 0 ? `${action}?${query}` : action);
  };

  return (
    <form action={action} onSubmit={applyFilters} className={styles.filters}>
      <label className={styles.field}>
        <span>Поиск</span>
        <input type="search" name="q" defaultValue={readParam(searchParams, "q")} placeholder="Название или описание" />
      </label>

      <label className={styles.field}>
        <span>Сортировка</span>
        <select name="sort" defaultValue={readParam(searchParams, "sort")}>
          {Object.entries(SORT_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>

      <label className={styles.field}>
        <span>Регион</span>
        <select name="location" defaultValue={readParam(searchParams, "location")}>
          <option value="">Вся Молдова</option>
          {flattenLocations(locations).map(({ location, depth }) => (
            <option key={location.id} value={location.slug}>
              {"  ".repeat(depth) + location.name}
            </option>
          ))}
        </select>
      </label>

      <label className={styles.field}>
        <span>Тип предложения</span>
        <select name="offer_type" defaultValue={readParam(searchParams, "offer_type")}>
          <option value="">Любой</option>
          {Object.entries(OFFER_TYPE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>

      <fieldset className={styles.field}>
        <legend>Цена</legend>
        <div className={styles.range}>
          <input type="number" min={0} name="price_min" placeholder="от" defaultValue={readParam(searchParams, "price_min")} />
          <input type="number" min={0} name="price_max" placeholder="до" defaultValue={readParam(searchParams, "price_max")} />
          <select name="currency" defaultValue={resolveCurrency(searchParams)} aria-label="Валюта">
            <option value="">Любая</option>
            {CURRENCIES.map((currency) => (
              <option key={currency}>{currency}</option>
            ))}
          </select>
        </div>
      </fieldset>

      {attributes.map((attribute) => (
        <AttributeFilter key={attribute.id} attribute={attribute} searchParams={searchParams} />
      ))}

      <div className={styles.actions}>
        <button type="submit">Показать</button>
        <Link href={action}>Сбросить</Link>
      </div>
    </form>
  );
}

function AttributeFilter({ attribute, searchParams }: { attribute: ListingAttribute; searchParams: PageSearchParams }) {
  const title = attribute.unit ? `${attribute.name}, ${attribute.unit}` : attribute.name;

  switch (attribute.type) {
    case "select": {
      const name = attributeFilterName(attribute.slug, "options");
      const chosen = readParamList(searchParams, name);
      return (
        <fieldset className={styles.field}>
          <legend>{title}</legend>
          <div className={styles.options}>
            {attribute.options.map((option) => (
              <label key={option.id} className={styles.option}>
                <input type="checkbox" name={name} value={option.id} defaultChecked={chosen.includes(String(option.id))} />
                {option.label}
              </label>
            ))}
          </div>
        </fieldset>
      );
    }
    case "number": {
      const minName = attributeFilterName(attribute.slug, "min");
      const maxName = attributeFilterName(attribute.slug, "max");
      return (
        <fieldset className={styles.field}>
          <legend>{title}</legend>
          <div className={styles.range}>
            <input type="number" name={minName} placeholder="от" defaultValue={readParam(searchParams, minName)} />
            <input type="number" name={maxName} placeholder="до" defaultValue={readParam(searchParams, maxName)} />
          </div>
        </fieldset>
      );
    }
    case "boolean": {
      const name = attributeFilterName(attribute.slug);
      return (
        <label className={styles.field}>
          <span>{title}</span>
          <select name={name} defaultValue={readParam(searchParams, name)}>
            <option value="">Неважно</option>
            <option value="1">Да</option>
            <option value="0">Нет</option>
          </select>
        </label>
      );
    }
    case "text": {
      const name = attributeFilterName(attribute.slug);
      return (
        <label className={styles.field}>
          <span>{title}</span>
          <input type="text" name={name} defaultValue={readParam(searchParams, name)} />
        </label>
      );
    }
  }
}

function flattenLocations(locations: LocationNode[], depth = 0): { location: LocationNode; depth: number }[] {
  return locations.flatMap((location) => [
    { location, depth },
    ...flattenLocations(location.children ?? [], depth + 1),
  ]);
}
