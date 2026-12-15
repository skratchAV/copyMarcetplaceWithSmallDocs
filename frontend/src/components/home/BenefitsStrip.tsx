import styles from "./BenefitsStrip.module.css";

type Benefit = { title: string; description: string };

export function BenefitsStrip({ benefits }: { benefits: Benefit[] }) {
  return (
    <ul className={styles.strip}>
      {benefits.map((benefit, index) => (
        <li key={benefit.title} className={styles.item}>
          <span className={styles.number} aria-hidden="true">
            {String(index + 1).padStart(2, "0")}
          </span>
          <h3 className={styles.title}>{benefit.title}</h3>
          <p className={styles.description}>{benefit.description}</p>
        </li>
      ))}
    </ul>
  );
}
