import Link from "next/link";
import styles from "./not-found.module.css";

export default function NotFound() {
  return (
    <div className={styles.notFound}>
      <h1>Страница не найдена</h1>
      <p>Объявление могли снять с публикации, или в адресе ошибка.</p>
      <Link href="/" className={styles.action}>
        На главную
      </Link>
    </div>
  );
}
