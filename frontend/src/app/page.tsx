import { connection } from "next/server";
import { Suspense } from "react";
import { BenefitsStrip } from "@/components/home/BenefitsStrip";
import { CategoryShowcase } from "@/components/home/CategoryShowcase";
import { ListingGrid } from "@/components/ListingGrid";
import { LoadingBlock } from "@/components/LoadingBlock";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { PromoBanner } from "@/components/ui/PromoBanner";
import { SectionHeader } from "@/components/ui/SectionHeader";
import { getCategoryTree, searchListings } from "@/lib/api/catalog";
import { formatListingsCount } from "@/lib/format";
import { BENEFITS, HERO_BANNER, SIDE_BANNERS } from "@/lib/homeShowcase";
import styles from "./page.module.css";

const LATEST_LISTINGS_COUNT = 10;
const AFFORDABLE_LISTINGS_COUNT = 3;

export default function HomePage() {
  return (
    <>
      <section className={styles.hero} aria-label="Акции и подборки">
        <PromoBanner
          {...HERO_BANNER}
          size="hero"
          footer={
            <Suspense fallback={null}>
              <LiveListingsCount />
            </Suspense>
          }
        />
        <div className={styles.heroSide}>
          {SIDE_BANNERS.map((banner) => (
            <PromoBanner key={banner.href} {...banner} />
          ))}
        </div>
      </section>

      <section className={styles.section}>
        <SectionHeader
          title="Рубрики"
          subtitle="Выберите, что ищете, — дальше помогут фильтры."
          action={{ label: "Все рубрики", href: "/categories" }}
        />
        <Suspense fallback={<LoadingBlock />}>
          <HomeCategories />
        </Suspense>
      </section>

      <section className={styles.section}>
        <SectionHeader title="Свежие объявления" subtitle="Только что опубликованы — успейте первыми." />
        <Suspense fallback={<LoadingBlock />}>
          <LatestListings />
        </Suspense>
      </section>

      <section className={styles.spotlight}>
        <div className={styles.spotlightIntro}>
          <span className={styles.spotlightEyebrow}>Выгодно</span>
          <h2 className={styles.spotlightTitle}>Самое доступное в леях</h2>
          <p className={styles.spotlightText}>
            Объявления с самой низкой ценой в местной валюте. Загляните — здесь часто бывают находки.
          </p>
          <ButtonLink href="/categories" variant="ghost">
            Искать по рубрикам
          </ButtonLink>
        </div>
        <Suspense fallback={<LoadingBlock />}>
          <AffordableListings />
        </Suspense>
      </section>

      <BenefitsStrip benefits={BENEFITS} />
    </>
  );
}

async function LiveListingsCount() {
  await connection();
  const { meta } = await searchListings(new URLSearchParams({ per_page: "1" }));

  return (
    <span className={styles.liveCount}>
      <span className={styles.liveDot} aria-hidden="true" />
      Сейчас {formatListingsCount(meta.total)}
    </span>
  );
}

async function HomeCategories() {
  await connection();
  const categories = await getCategoryTree();
  const totals = await Promise.all(
    categories.map(async (category) => {
      const { meta } = await searchListings(new URLSearchParams({ category: category.slug, per_page: "1" }));
      return [category.slug, meta.total] as const;
    }),
  );

  return <CategoryShowcase categories={categories} listingsCountBySlug={Object.fromEntries(totals)} />;
}

async function LatestListings() {
  await connection();
  const { data } = await searchListings(new URLSearchParams({ sort: "newest", per_page: String(LATEST_LISTINGS_COUNT) }));
  return <ListingGrid listings={data} />;
}

async function AffordableListings() {
  await connection();
  const { data } = await searchListings(
    new URLSearchParams({ currency: "MDL", sort: "price_asc", per_page: String(AFFORDABLE_LISTINGS_COUNT) }),
  );
  return <ListingGrid listings={data} emptyMessage="Пока нет объявлений в леях." />;
}
