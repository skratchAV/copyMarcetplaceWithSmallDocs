"use client";

import { useOptimistic, useTransition } from "react";
import { setFavorite } from "@/lib/actions/favorites";
import styles from "./FavoriteButton.module.css";

type FavoriteButtonProps = {
  listingId: number;
  initialFavorite: boolean;
  returnPath: string;
  variant?: "overlay" | "inline";
};

export function FavoriteButton({ listingId, initialFavorite, returnPath, variant = "overlay" }: FavoriteButtonProps) {
  const [favorite, setOptimisticFavorite] = useOptimistic(initialFavorite);
  const [pending, startTransition] = useTransition();
  const label = favorite ? "Убрать из избранного" : "В избранное";

  const toggle = () => {
    startTransition(async () => {
      setOptimisticFavorite(!favorite);
      await setFavorite(listingId, !favorite, returnPath);
    });
  };

  return (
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
  );
}
