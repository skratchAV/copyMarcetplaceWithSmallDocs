import type { ComponentProps } from "react";
import styles from "./AuthForm.module.css";

type AuthFieldProps = Omit<ComponentProps<"input">, "name"> & {
  name: string;
  label: string;
  hint?: string;
  errors?: string[];
};

export function AuthField({ name, label, hint, errors, ...inputProps }: AuthFieldProps) {
  const errorId = `${name}-error`;
  return (
    <div className={styles.field}>
      <label htmlFor={name} className={styles.label}>
        {label}
      </label>
      <input
        {...inputProps}
        id={name}
        name={name}
        className={styles.input}
        aria-invalid={errors ? true : undefined}
        aria-describedby={errors ? errorId : undefined}
      />
      {hint && <span className={styles.hint}>{hint}</span>}
      {errors?.map((message) => (
        <p key={message} id={errorId} className={styles.error}>
          {message}
        </p>
      ))}
    </div>
  );
}
