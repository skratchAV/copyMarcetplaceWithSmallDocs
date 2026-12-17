import type { Metadata } from "next";
import { Suspense } from "react";
import { CategoryPicker } from "@/components/listing-form/CategoryPicker";
import { ListingForm } from "@/components/listing-form/ListingForm";
import { LoadingBlock } from "@/components/LoadingBlock";
import { ApiError } from "@/lib/api/client";
import { getCategory, getCategoryTree, getLocationTree } from "@/lib/api/catalog";
import type { CategoryDetails } from "@/lib/api/types";
import { readParam } from "@/lib/catalogSearchParams";
import { leafCategoryChoices, locationChoices } from "@/lib/categoryTree";
import { requireViewer } from "@/lib/session";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Подать объявление" };

export default function NewListingPage({ searchParams }: PageProps<"/listings/new">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <NewListing searchParams={searchParams} />
    </Suspense>
  );
}

async function findCategory(slug: string): Promise<CategoryDetails | null> {
  if (!slug) return null;
  try {
    return await getCategory(slug);
  } catch (error) {
    if (error instanceof ApiError && error.isNotFound) return null;
    throw error;
  }
}

async function NewListing({ searchParams }: Pick<PageProps<"/listings/new">, "searchParams">) {
  const query = await searchParams;
  const slug = readParam(query, "category");
  await requireViewer(slug ? `/listings/new?category=${encodeURIComponent(slug)}` : "/listings/new");

  const [categoryTree, locationTree, category] = await Promise.all([
    getCategoryTree(),
    getLocationTree(),
    findCategory(slug),
  ]);
  const acceptsListings = category?.accepts_listings ?? false;

  return (
    <div className={styles.card}>
      <h1 className={styles.title}>Подать объявление</h1>
      <CategoryPicker choices={leafCategoryChoices(categoryTree)} selected={acceptsListings ? slug : ""} />
      {slug && !acceptsListings && (
        <p className={styles.note}>В этой рубрике нельзя разместить объявление, выберите другую.</p>
      )}
      {category && acceptsListings && (
        <ListingForm key={category.id} category={category} locations={locationChoices(locationTree)} />
      )}
    </div>
  );
}
