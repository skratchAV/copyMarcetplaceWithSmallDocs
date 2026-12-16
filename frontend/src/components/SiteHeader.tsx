import Link from "next/link";
import { Suspense } from "react";
import { HeaderAccount } from "./HeaderAccount";
import styles from "./SiteHeader.module.css";

export function SiteHeader() {
  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <Link href="/" className={styles.logo} aria-label="Marketplace, на главную">
          <span className={styles.logoMark}>999</span>
          <span className={styles.logoText}>Marketplace</span>
        </Link>
        <nav className={styles.nav}>
          <Link href="/categories" className={styles.navLink}>
            Все категории
          </Link>
          <Suspense fallback={null}>
            <HeaderAccount />
          </Suspense>
        </nav>
      </div>
    </header>
  );
}
