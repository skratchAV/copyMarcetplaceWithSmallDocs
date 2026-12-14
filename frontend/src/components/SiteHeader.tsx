import Link from "next/link";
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
        </nav>
      </div>
    </header>
  );
}
