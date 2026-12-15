import type { ReactNode } from "react";

const ICON_PATHS: Record<string, ReactNode> = {
  transport: (
    <>
      <path d="M5 17h14M4 17v-4.5l2.2-4.4A2 2 0 0 1 8 7h8a2 2 0 0 1 1.8 1.1L20 12.5V17" />
      <path d="M4 12.5h16" />
      <circle cx="7.5" cy="17" r="1.8" />
      <circle cx="16.5" cy="17" r="1.8" />
    </>
  ),
  motorcycles: (
    <>
      <circle cx="5.5" cy="16" r="3" />
      <circle cx="18.5" cy="16" r="3" />
      <path d="M8.5 16h5l3-6h-4M14 7h3l1.5 3M5.5 16l3-5h5" />
    </>
  ),
  "real-estate": (
    <>
      <path d="M4 20V10l8-6 8 6v10" />
      <path d="M9.5 20v-6h5v6M3 20h18" />
    </>
  ),
  apartments: (
    <>
      <rect x="5" y="3" width="14" height="18" rx="1.5" />
      <path d="M9 7h1M14 7h1M9 11h1M14 11h1M9 15h1M14 15h1M11 21v-3h2v3" />
    </>
  ),
  electronics: (
    <>
      <rect x="3" y="5" width="18" height="11" rx="2" />
      <path d="M8 20h8M12 16v4" />
    </>
  ),
  phones: (
    <>
      <rect x="7" y="2.5" width="10" height="19" rx="2.5" />
      <path d="M11 18.5h2" />
    </>
  ),
  laptops: (
    <>
      <rect x="5" y="5" width="14" height="10" rx="1.5" />
      <path d="M3 19h18l-2-4H5z" />
    </>
  ),
};
ICON_PATHS.cars = ICON_PATHS.transport;
ICON_PATHS.houses = ICON_PATHS["real-estate"];

const FALLBACK_ICON = (
  <>
    <rect x="4" y="4" width="7" height="7" rx="1.5" />
    <rect x="13" y="4" width="7" height="7" rx="1.5" />
    <rect x="4" y="13" width="7" height="7" rx="1.5" />
    <rect x="13" y="13" width="7" height="7" rx="1.5" />
  </>
);

/** Рубрики приходят из API, поэтому для незнакомого slug рисуется нейтральная иконка-сетка. */
export function CategoryIcon({ slug, className }: { slug: string; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {ICON_PATHS[slug] ?? FALLBACK_ICON}
    </svg>
  );
}
