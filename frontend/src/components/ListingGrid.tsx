import Link from "next/link";
import type { ListingSummary } from "@/lib/api/types";
import { formatDate, formatPrice } from "@/lib/format";
import { FavoriteButton } from "./FavoriteButton";
import { ListingCover } from "./ListingCover";
import styles from "./ListingGrid.module.css";
import { OfferTypeBadge } from "./OfferTypeBadge";

type ListingGridProps = {
  listings: ListingSummary[];
  emptyMessage?: string;
  viewerId?: number | null;
  /** Без адреса возврата сердечки не показываются: гостя после входа некуда вернуть. */
  returnPath?: string;
};

export function ListingGrid({ listings, emptyMessage = "Объявлений пока нет.", viewerId, returnPath }: ListingGridProps) {
  if (listings.length === 0) {
    return <p className={styles.empty}>{emptyMessage}</p>;
  }

  return (
    <ul className={styles.grid}>
      {listings.map((listing) => (
        <li key={listing.id} className={styles.item}>
          <Link href={`/listings/${listing.id}`} className={styles.card}>
            <ListingCover src={listing.cover_url} alt={listing.title} className={styles.cover} />
            <div className={styles.body}>
              <OfferTypeBadge offerType={listing.offer_type} />
              <h3 className={styles.title}>{listing.title}</h3>
              <strong className={styles.price}>{formatPrice(listing.price)}</strong>
              <div className={styles.meta}>
                {listing.location && <span>{listing.location.name}</span>}
                <time dateTime={listing.published_at ?? undefined}>{formatDate(listing.published_at)}</time>
              </div>
            </div>
          </Link>
          {listing.is_available === false && <span className={styles.unavailable}>Недоступно</span>}
          {returnPath && listing.author_id !== viewerId && (
            <FavoriteButton listingId={listing.id} initialFavorite={listing.is_favorite} returnPath={returnPath} />
          )}
        </li>
      ))}
    </ul>
  );
}
