import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { CatalogFilters } from "@/components/CatalogFilters";
import { categoryHref } from "@/components/CategoryTree";
import { ListingGrid } from "@/components/ListingGrid";
import { LoadingBlock } from "@/components/LoadingBlock";
import { Pagination } from "@/components/Pagination";
import { getSessionToken, getViewer } from "@/lib/session";
import { getCategory, getLocationTree, searchListings } from "@/lib/api/catalog";
import { ApiError } from "@/lib/api/client";
import type { CategoryDetails } from "@/lib/api/types";
import { buildListingsApiQuery, hrefWithPage, type PageSearchParams } from "@/lib/catalogSearchParams";
import styles from "./page.module.css";

export default function CategoryPage({ params, searchParams }: PageProps<"/categories/[slug]">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <CategoryCatalog params={params} searchParams={searchParams} />
    </Suspense>
  );
}

async function CategoryCatalog({ params, searchParams }: PageProps<"/categories/[slug]">) {
  const { slug } = await params;
  const filters: PageSearchParams = await searchParams;
  const category = await getCategory(slug).catch(notFoundOnMissing);
  const filterableAttributes = category.listing_attributes.filter((attribute) => attribute.is_filterable);

  return (
    <>
      <Breadcrumbs
        items={[
          { label: "Главная", href: "/" },
          { label: "Все категории", href: "/categories" },
          ...category.breadcrumbs.map((crumb) => ({ label: crumb.name, href: categoryHref(crumb.slug) })),
        ]}
      />
      <h1>{category.name}</h1>
      <SubcategoryLinks category={category} />

      <div className={styles.layout}>
        <aside>
          <CatalogFilters
            key={`${category.slug}:${JSON.stringify(filters)}`}
            action={categoryHref(category.slug)}
            attributes={filterableAttributes}
            locations={await getLocationTree()}
            searchParams={filters}
          />
        </aside>
        <section className={styles.results}>
          <CategoryListings categorySlug={category.slug} filters={filters} />
        </section>
      </div>
    </>
  );
}

function SubcategoryLinks({ category }: { category: CategoryDetails }) {
  if (category.children.length === 0) return null;

  return (
    <ul className={styles.subcategories}>
      {category.children.map((child) => (
        <li key={child.id}>
          <Link href={categoryHref(child.slug)}>{child.name}</Link>
        </li>
      ))}
    </ul>
  );
}

async function CategoryListings({ categorySlug, filters }: { categorySlug: string; filters: PageSearchParams }) {
  const token = await getSessionToken();
  const [result, viewer] = await Promise.all([
    searchListings(buildListingsApiQuery(filters, categorySlug), token).catch(nullOnInvalidFilters),
    getViewer(),
  ]);

  if (result === null) {
    return <p className={styles.error}>Некорректные параметры фильтра. Измените условия или сбросьте фильтры.</p>;
  }

  return (
    <>
      <p className={styles.total}>Найдено объявлений: {result.meta.total}</p>
      <ListingGrid
        listings={result.data}
        emptyMessage="По этим условиям объявлений нет. Ослабьте фильтры или выберите другой регион."
        viewerId={viewer?.id}
        returnPath={hrefWithPage(categoryHref(categorySlug), filters, result.meta.current_page)}
      />
      <Pagination path={categoryHref(categorySlug)} currentPage={result.meta.current_page} lastPage={result.meta.last_page} searchParams={filters} />
    </>
  );
}

/** Адрес с фильтрами можно поправить руками, и бэк отклонит его с 422 — это не повод для страницы ошибки. */
function nullOnInvalidFilters(error: unknown): null {
  if (error instanceof ApiError && error.isValidationError) return null;
  throw error;
}

function notFoundOnMissing(error: unknown): never {
  if (error instanceof ApiError && error.isNotFound) notFound();
  throw error;
}
