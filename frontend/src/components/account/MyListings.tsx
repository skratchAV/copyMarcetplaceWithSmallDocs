import Link from "next/link";
import { ListingCover } from "@/components/ListingCover";
import type { OwnListing } from "@/lib/api/types";
import { formatDate, formatPrice, LISTING_STATUS_LABELS } from "@/lib/format";
import styles from "./MyListings.module.css";

function statusLabel(listing: OwnListing): string {
  // Срок публикации истёк, а статус ещё «активно»: в каталоге объявления уже нет.
  if (listing.status === "active" && !listing.is_visible_in_catalog) return LISTING_STATUS_LABELS.expired;
  return LISTING_STATUS_LABELS[listing.status];
}

export function MyListings({ listings }: { listings: OwnListing[] }) {
  if (listings.length === 0) {
    return <p className={styles.empty}>У вас пока нет объявлений</p>;
  }

  return (
    <ul className={styles.list}>
      {listings.map((listing) => (
        <li key={listing.id} className={styles.item}>
          <ListingCover src={listing.cover_url} alt={listing.title} className={styles.cover} />
          <div className={styles.body}>
            <Link href={`/listings/${listing.id}`} className={styles.title}>
              {listing.title}
            </Link>
            <strong className={styles.price}>{formatPrice(listing.price)}</strong>
            <div className={styles.meta}>
              <span className={listing.is_visible_in_catalog ? styles.statusLive : styles.statusHidden}>
                {statusLabel(listing)}
              </span>
              <span>Просмотров: {listing.views_count}</span>
              {listing.expires_at && listing.is_visible_in_catalog && (
                <span>до {formatDate(listing.expires_at)}</span>
              )}
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}
