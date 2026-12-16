import Link from "next/link";
import { logout } from "@/lib/actions/auth";
import { getViewer } from "@/lib/session";
import styles from "./SiteHeader.module.css";

export async function HeaderAccount() {
  const viewer = await getViewer();

  if (!viewer) {
    return (
      <Link href="/login" className={styles.navLink}>
        Войти
      </Link>
    );
  }

  const unread = viewer.unread_messages_count ?? 0;

  return (
    <>
      <Link href="/favorites" className={styles.navLink}>
        Избранное
      </Link>
      <Link href="/messages" className={styles.navLink}>
        Сообщения
        {unread > 0 && <span className={styles.badge}>{unread}</span>}
      </Link>
      <span className={styles.userName}>{viewer.name}</span>
      <form action={logout}>
        <button type="submit" className={styles.logoutButton}>
          Выйти
        </button>
      </form>
    </>
  );
}
