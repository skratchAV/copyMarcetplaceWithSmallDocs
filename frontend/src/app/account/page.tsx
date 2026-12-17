import type { Metadata } from "next";
import { Suspense } from "react";
import { MyListings } from "@/components/account/MyListings";
import { ProfileForm } from "@/components/account/ProfileForm";
import { LoadingBlock } from "@/components/LoadingBlock";
import { Pagination } from "@/components/Pagination";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { getMyListings } from "@/lib/api/account";
import { readParam } from "@/lib/catalogSearchParams";
import { formatDate } from "@/lib/format";
import { requireViewer } from "@/lib/session";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Личный кабинет" };

export default function AccountPage({ searchParams }: PageProps<"/account">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Account searchParams={searchParams} />
    </Suspense>
  );
}

async function Account({ searchParams }: Pick<PageProps<"/account">, "searchParams">) {
  const { viewer, token } = await requireViewer("/account");
  const query = await searchParams;
  const page = Math.max(1, Number.parseInt(readParam(query, "page"), 10) || 1);
  const listings = await getMyListings(token, page);

  return (
    <>
      <div className={styles.heading}>
        <h1>Личный кабинет</h1>
        <ButtonLink href="/listings/new" size="lg">
          Подать объявление
        </ButtonLink>
      </div>
      <div className={styles.layout}>
        <section className={styles.panel} aria-labelledby="profile-title">
          <h2 id="profile-title" className={styles.sectionTitle}>
            Мои данные
          </h2>
          {viewer.member_since && <p className={styles.note}>На сайте с {formatDate(viewer.member_since)}</p>}
          <ProfileForm viewer={viewer} />
        </section>
        <section aria-labelledby="listings-title">
          <h2 id="listings-title" className={styles.sectionTitle}>
            Мои объявления
            {listings.meta.total > 0 && <span className={styles.count}>{listings.meta.total}</span>}
          </h2>
          <MyListings listings={listings.data} />
          <Pagination
            path="/account"
            currentPage={listings.meta.current_page}
            lastPage={listings.meta.last_page}
            searchParams={query}
          />
        </section>
      </div>
    </>
  );
}
