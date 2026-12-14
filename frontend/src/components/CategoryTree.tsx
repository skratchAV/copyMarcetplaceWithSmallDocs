import Link from "next/link";
import type { CategoryNode } from "@/lib/api/types";
import styles from "./CategoryTree.module.css";

export function categoryHref(slug: string): string {
  return `/categories/${slug}`;
}

/** Указатель рубрик: корневая рубрика крупно, её подрубрики — рядом в строку. */
export function CategoryTree({ categories }: { categories: CategoryNode[] }) {
  return (
    <ul className={styles.index}>
      {categories.map((category) => (
        <li key={category.id} className={styles.row}>
          <Link href={categoryHref(category.slug)} className={styles.rootLink}>
            {category.name}
          </Link>
          {category.children && category.children.length > 0 && (
            <ul className={styles.children}>
              {category.children.map((child) => (
                <li key={child.id}>
                  <Link href={categoryHref(child.slug)} className={styles.childLink}>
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
