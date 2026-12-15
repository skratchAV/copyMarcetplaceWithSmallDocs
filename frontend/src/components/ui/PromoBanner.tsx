import Link from "next/link";
import type { ReactNode } from "react";
import { CategoryIcon } from "./CategoryIcon";
import styles from "./PromoBanner.module.css";

export type PromoBannerTone = "slate" | "lilac" | "deep";

export type PromoBannerContent = {
  eyebrow: string;
  title: string;
  description: string;
  href: string;
  actionLabel: string;
  tone: PromoBannerTone;
  iconSlug: string;
};

type PromoBannerProps = PromoBannerContent & { size?: "hero" | "tile"; footer?: ReactNode };

/** Весь баннер — одна ссылка: по нему удобно попадать пальцем, а «кнопка» внутри лишь подсказывает действие. */
export function PromoBanner({
  eyebrow,
  title,
  description,
  href,
  actionLabel,
  tone,
  iconSlug,
  size = "tile",
  footer,
}: PromoBannerProps) {
  return (
    <Link href={href} className={`${styles.banner} ${styles[tone]} ${styles[size]}`}>
      <span className={styles.orbPrimary} aria-hidden="true" />
      <span className={styles.orbSecondary} aria-hidden="true" />
      <CategoryIcon slug={iconSlug} className={styles.art} />

      <span className={styles.eyebrow}>{eyebrow}</span>
      <span className={styles.title}>{title}</span>
      <span className={styles.description}>{description}</span>

      <span className={styles.bottom}>
        <span className={styles.action}>
          {actionLabel}
          <span aria-hidden="true">→</span>
        </span>
        {footer}
      </span>
    </Link>
  );
}
