"use client";

import { useState } from "react";
import styles from "./ListingCover.module.css";

type ListingCoverProps = { src: string | null; alt: string; className?: string };

/** Фото может не загрузиться (удалено из хранилища), тогда вместо битой картинки — заглушка. */
export function ListingCover({ src, alt, className }: ListingCoverProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const classNames = [styles.cover, className].filter(Boolean).join(" ");

  if (!src || failedSrc === src) {
    return (
      <div className={`${classNames} ${styles.placeholder}`} role="img" aria-label={alt}>
        Нет фото
      </div>
    );
  }

  const markFailed = () => setFailedSrc(src);
  // Картинка из серверного HTML может не загрузиться ещё до гидратации, и тогда onError уже не сработает.
  const detectFailureBeforeHydration = (image: HTMLImageElement | null) => {
    if (image?.complete && image.naturalWidth === 0) markFailed();
  };

  return (
    // eslint-disable-next-line @next/next/no-img-element -- фото отдаёт бэк, оптимизатор Next не пускает localhost
    <img
      ref={detectFailureBeforeHydration}
      src={src}
      alt={alt}
      className={classNames}
      loading="lazy"
      onError={markFailed}
    />
  );
}
