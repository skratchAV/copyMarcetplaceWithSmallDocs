import type { Metadata } from "next";
import { Suspense } from "react";
import { ListingGrid } from "@/components/ListingGrid";
import { LoadingBlock } from "@/components/LoadingBlock";
import { Pagination } from "@/components/Pagination";
import { getFavorites } from "@/lib/api/favorites";
import { hrefWithPage, readParam } from "@/lib/catalogSearchParams";
import { requireViewer } from "@/lib/session";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Избранное" };

export default function FavoritesPage({ searchParams }: PageProps<"/favorites">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Favorites searchParams={searchParams} />
    </Suspense>
  );
}

async function Favorites({ searchParams }: Pick<PageProps<"/favorites">, "searchParams">) {
  const { viewer, token } = await requireViewer("/favorites");
  const query = await searchParams;
  const page = Math.max(1, Number.parseInt(readParam(query, "page"), 10) || 1);
  const result = await getFavorites(token, page);

  return (
    <>
      <h1>Избранное</h1>
      {result.meta.total > 0 && <p className={styles.total}>Объявлений в избранном: {result.meta.total}</p>}
      <ListingGrid
        listings={result.data}
        emptyMessage="В избранном пока ничего нет"
        viewerId={viewer.id}
        returnPath={hrefWithPage("/favorites", query, result.meta.current_page)}
      />
      <Pagination path="/favorites" currentPage={result.meta.current_page} lastPage={result.meta.last_page} searchParams={query} />
    </>
  );
}
