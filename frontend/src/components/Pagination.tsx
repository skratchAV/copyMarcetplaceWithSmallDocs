import Link from "next/link";
import { hrefWithPage, type PageSearchParams } from "@/lib/catalogSearchParams";
import styles from "./Pagination.module.css";

const NEIGHBOUR_PAGES = 2;

type PaginationProps = { path: string; currentPage: number; lastPage: number; searchParams: PageSearchParams };

export function Pagination({ path, currentPage, lastPage, searchParams }: PaginationProps) {
  if (lastPage <= 1) return null;

  const firstShown = Math.max(1, currentPage - NEIGHBOUR_PAGES);
  const lastShown = Math.min(lastPage, currentPage + NEIGHBOUR_PAGES);
  const pages = Array.from({ length: lastShown - firstShown + 1 }, (_, index) => firstShown + index);

  return (
    <nav aria-label="Страницы" className={styles.pagination}>
      {currentPage > 1 && <Link href={hrefWithPage(path, searchParams, currentPage - 1)}>Назад</Link>}
      {pages.map((page) =>
        page === currentPage ? (
          <span key={page} aria-current="page" className={styles.current}>
            {page}
          </span>
        ) : (
          <Link key={page} href={hrefWithPage(path, searchParams, page)}>
            {page}
          </Link>
        ),
      )}
      {currentPage < lastPage && <Link href={hrefWithPage(path, searchParams, currentPage + 1)}>Дальше</Link>}
    </nav>
  );
}
