"use client";

import { useOptimistic, useState, useTransition } from "react";
import { setFavorite } from "@/lib/actions/favorites";
import styles from "./FavoriteButton.module.css";

type FavoriteButtonProps = {
  listingId: number;
  initialFavorite: boolean;
  returnPath: string;
  variant?: "overlay" | "inline";
};

export function FavoriteButton({ listingId, initialFavorite, returnPath, variant = "overlay" }: FavoriteButtonProps) {
  // Страницы не перерисовываются после клика (иначе каталог перестроился бы под новое избранное),
  // поэтому подтверждённое состояние хранится здесь.
  const [confirmed, setConfirmed] = useState(initialFavorite);
  const [favorite, setOptimisticFavorite] = useOptimistic(confirmed);
  const [pending, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);
  const label = favorite ? "Убрать из избранного" : "В избранное";

  const toggle = () => {
    setError(null);
    startTransition(async () => {
      setOptimisticFavorite(!favorite);
      const result = await setFavorite(listingId, !favorite, returnPath);
      if (result.ok) setConfirmed(!favorite);
      else setError(result.error);
    });
  };

  return (
    <>
      <button
        type="button"
        onClick={toggle}
        disabled={pending}
        aria-pressed={favorite}
        aria-label={variant === "overlay" ? label : undefined}
        title={label}
        className={`${styles.button} ${variant === "overlay" ? styles.overlay : styles.inline}`}
      >
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" className={styles.heart}>
          <path d="M12 20.5s-8-4.9-8-11A4.5 4.5 0 0 1 12 6.8 4.5 4.5 0 0 1 20 9.5c0 6.1-8 11-8 11z" />
        </svg>
        {variant === "inline" && <span>{label}</span>}
      </button>
      {error && (
        <span role="alert" className={styles.error}>
          {error}
        </span>
      )}
    </>
  );
}
