import Link from "next/link";
import type { ComponentProps } from "react";
import styles from "./ButtonLink.module.css";

type ButtonVariant = "primary" | "secondary" | "ghost";
type ButtonSize = "md" | "lg";

type ButtonLinkProps = ComponentProps<typeof Link> & { variant?: ButtonVariant; size?: ButtonSize };

/** Лайм (primary) — только для главного действия экрана, остальные действия — secondary или ghost. */
export function ButtonLink({ variant = "primary", size = "md", className, children, ...linkProps }: ButtonLinkProps) {
  const classNames = [styles.button, styles[variant], styles[size], className].filter(Boolean).join(" ");

  return (
    <Link {...linkProps} className={classNames}>
      {children}
    </Link>
  );
}
