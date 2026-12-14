import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { CategoryTree } from "@/components/CategoryTree";
import { ListingGrid } from "@/components/ListingGrid";
import { LoadingBlock } from "@/components/LoadingBlock";
import { getCategoryTree, searchListings } from "@/lib/api/catalog";
import styles from "./page.module.css";

const LATEST_LISTINGS_COUNT = 12;

export default function HomePage() {
  return (
    <>
      <section className={styles.intro}>
        <h1>Объявления по всей Молдове</h1>
        <p>Машины, квартиры и техника от частных продавцов. Выберите рубрику, чтобы начать.</p>
      </section>

      <section className={styles.section} aria-label="Рубрики">
        <Suspense fallback={<LoadingBlock />}>
          <HomeCategories />
        </Suspense>
      </section>

      <section className={styles.section}>
        <div className={styles.sectionHeader}>
          <h2>Новые объявления</h2>
          <Link href="/categories">Все рубрики</Link>
        </div>
        <Suspense fallback={<LoadingBlock />}>
          <LatestListings />
        </Suspense>
      </section>
    </>
  );
}

async function HomeCategories() {
  await connection();
  return <CategoryTree categories={await getCategoryTree()} />;
}

async function LatestListings() {
  await connection();
  const { data } = await searchListings(new URLSearchParams({ per_page: String(LATEST_LISTINGS_COUNT) }));
  return <ListingGrid listings={data} />;
}
