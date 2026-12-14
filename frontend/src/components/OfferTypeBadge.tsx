import type { OfferType } from "@/lib/api/types";
import { OFFER_TYPE_LABELS } from "@/lib/format";
import styles from "./OfferTypeBadge.module.css";

export function OfferTypeBadge({ offerType }: { offerType: OfferType }) {
  return <span className={styles.badge}>{OFFER_TYPE_LABELS[offerType]}</span>;
}
