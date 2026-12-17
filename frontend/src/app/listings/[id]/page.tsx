import { notFound } from "next/navigation";
import { Suspense } from "react";
import Link from "next/link";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { categoryHref } from "@/components/CategoryTree";
import { FavoriteButton } from "@/components/FavoriteButton";
import { ContactSellerForm } from "@/components/chat/ContactSellerForm";
import { ListingCover } from "@/components/ListingCover";
import { ListingGrid } from "@/components/ListingGrid";
import { LoadingBlock } from "@/components/LoadingBlock";
import { getListing, getSimilarListings } from "@/lib/api/catalog";
import { ApiError } from "@/lib/api/client";
import type { Listing } from "@/lib/api/types";
import { OfferTypeBadge } from "@/components/OfferTypeBadge";
import { formatAttributeValue, formatDate, formatPrice } from "@/lib/format";
import { getViewer } from "@/lib/session";
import styles from "./page.module.css";

const LISTING_ID_PATTERN = /^\d{1,18}$/;

export default function ListingPage({ params }: PageProps<"/listings/[id]">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <ListingDetails params={params} />
    </Suspense>
  );
}

async function ListingDetails({ params }: Pick<PageProps<"/listings/[id]">, "params">) {
  const { id } = await params;
  if (!LISTING_ID_PATTERN.test(id)) notFound();

  const listing = await getListing(id).catch(notFoundOnMissing);

  return (
    <>
      <Breadcrumbs
        items={[
          { label: "Главная", href: "/" },
          ...(listing.category ? [{ label: listing.category.name, href: categoryHref(listing.category.slug) }] : []),
          { label: listing.title },
        ]}
      />

      <article className={styles.listing}>
        <div className={styles.main}>
          <ListingGallery listing={listing} />

          {listing.attributes.length > 0 && (
            <section className={styles.panel}>
              <h2>Характеристики</h2>
              <dl className={styles.attributes}>
                {listing.attributes.map((attribute) => (
                  <div key={attribute.slug}>
                    <dt>{attribute.name}</dt>
                    <dd>{formatAttributeValue(attribute)}</dd>
                  </div>
                ))}
              </dl>
            </section>
          )}

          <section className={styles.panel}>
            <h2>Описание</h2>
            <p className={styles.description}>{listing.description}</p>
          </section>
        </div>

        <aside className={styles.sidebar}>
          <div className={`${styles.panel} ${styles.summary}`}>
            <OfferTypeBadge offerType={listing.offer_type} />
            <h1 className={styles.title}>{listing.title}</h1>
            <strong className={styles.price}>{formatPrice(listing.price)}</strong>
            <Suspense fallback={null}>
              <ListingFavorite listing={listing} />
            </Suspense>
            <dl className={styles.facts}>
              {listing.location && <Fact label="Регион" value={listing.location.name} />}
              <Fact label="Опубликовано" value={formatDate(listing.published_at)} />
              <Fact label="Просмотров" value={String(listing.views_count)} />
            </dl>
          </div>

          {listing.author && (
            <div className={styles.panel}>
              <h2>Продавец</h2>
              <p className={styles.author}>{listing.author.name}</p>
              {listing.author.member_since && (
                <p className={styles.muted}>На сайте с {formatDate(listing.author.member_since)}</p>
              )}
            </div>
          )}

          {listing.author && (
            <Suspense fallback={null}>
              <ContactSeller listing={listing} authorId={listing.author.id} />
            </Suspense>
          )}
        </aside>
      </article>

      <Suspense fallback={null}>
        <SimilarListings listingId={listing.id} />
      </Suspense>
    </>
  );
}

async function SimilarListings({ listingId }: { listingId: number }) {
  const [listings, viewer] = await Promise.all([getSimilarListings(String(listingId)), getViewer()]);
  if (listings.length === 0) return null;

  return (
    <section className={styles.similar}>
      <h2>Похожие объявления</h2>
      <ListingGrid listings={listings} viewerId={viewer?.id ?? null} returnPath={`/listings/${listingId}`} />
    </section>
  );
}

async function ListingFavorite({ listing }: { listing: Listing }) {
  const viewer = await getViewer();
  if (viewer?.id === listing.author?.id) return null;

  return (
    <FavoriteButton
      listingId={listing.id}
      initialFavorite={listing.is_favorite}
      returnPath={`/listings/${listing.id}`}
      variant="inline"
    />
  );
}

async function ContactSeller({ listing, authorId }: { listing: Listing; authorId: number }) {
  const viewer = await getViewer();
  if (viewer?.id === authorId) return null;

  return (
    <div className={styles.panel}>
      {viewer ? (
        <ContactSellerForm listingId={listing.id} />
      ) : (
        <Link href={`/login?next=${encodeURIComponent(`/listings/${listing.id}`)}`} className={styles.loginLink}>
          Войти, чтобы написать продавцу
        </Link>
      )}
    </div>
  );
}

function ListingGallery({ listing }: { listing: Listing }) {
  const [cover, ...rest] = listing.images;

  return (
    <div className={styles.gallery}>
      <ListingCover src={cover?.url ?? null} alt={listing.title} className={styles.cover} />
      {rest.length > 0 && (
        <ul className={styles.thumbnails}>
          {rest.map((image, index) => (
            <li key={image.id}>
              <ListingCover src={image.url} alt={`${listing.title}, фото ${index + 2}`} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function notFoundOnMissing(error: unknown): never {
  if (error instanceof ApiError && error.isNotFound) notFound();
  throw error;
}
