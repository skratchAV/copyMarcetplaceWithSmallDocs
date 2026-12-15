import Link from "next/link";
import { categoryHref } from "@/components/CategoryTree";
import { CategoryIcon } from "@/components/ui/CategoryIcon";
import type { CategoryNode } from "@/lib/api/types";
import { formatListingsCount } from "@/lib/format";
import styles from "./CategoryShowcase.module.css";

type CategoryShowcaseProps = {
  categories: CategoryNode[];
  listingsCountBySlug: Record<string, number>;
};

/** Плитки корневых рубрик с живым числом объявлений и быстрыми ссылками на подрубрики. */
export function CategoryShowcase({ categories, listingsCountBySlug }: CategoryShowcaseProps) {
  return (
    <ul className={styles.grid}>
      {categories.map((category) => (
        <li key={category.id} className={styles.tile}>
          <Link href={categoryHref(category.slug)} className={styles.main}>
            <span className={styles.iconBadge}>
              <CategoryIcon slug={category.slug} className={styles.icon} />
            </span>
            <span className={styles.name}>{category.name}</span>
            {listingsCountBySlug[category.slug] !== undefined && (
              <span className={styles.count}>{formatListingsCount(listingsCountBySlug[category.slug])}</span>
            )}
            <span className={styles.arrow} aria-hidden="true">
              →
            </span>
          </Link>

          {category.children && category.children.length > 0 && (
            <ul className={styles.children}>
              {category.children.map((child) => (
                <li key={child.id}>
                  <Link href={categoryHref(child.slug)} className={styles.childLink}>
                    <CategoryIcon slug={child.slug} className={styles.childIcon} />
                    {child.name}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ul>
  );
}
