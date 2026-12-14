import styles from "./LoadingBlock.module.css";

export function LoadingBlock({ label = "Загрузка…" }: { label?: string }) {
  return (
    <div className={styles.loading} role="status">
      {label}
    </div>
  );
}
