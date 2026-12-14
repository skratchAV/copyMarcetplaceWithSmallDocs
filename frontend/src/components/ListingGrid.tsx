import Link from "next/link";
import type { ListingSummary } from "@/lib/api/types";
import { formatDate, formatPrice } from "@/lib/format";
import { ListingCover } from "./ListingCover";
import styles from "./ListingGrid.module.css";
import { OfferTypeBadge } from "./OfferTypeBadge";

type ListingGridProps = { listings: ListingSummary[]; emptyMessage?: string };

export function ListingGrid({ listings, emptyMessage = "Объявлений пока нет." }: ListingGridProps) {
  if (listings.length === 0) {
    return <p className={styles.empty}>{emptyMessage}</p>;
  }

  return (
    <ul className={styles.grid}>
      {listings.map((listing) => (
        <li key={listing.id}>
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
        </li>
      ))}
    </ul>
  );
}
