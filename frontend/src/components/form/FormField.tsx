import type { ReactNode } from "react";
import styles from "./Form.module.css";

type FormFieldProps = {
  /** id поля ввода: к нему привязана подпись, а ошибки получают id `${controlId}-error`. */
  controlId: string;
  label: string;
  hint?: string;
  errors?: string[];
  children: ReactNode;
};

function fieldErrorId(controlId: string): string {
  return `${controlId}-error`;
}

export function FormField({ controlId, label, hint, errors, children }: FormFieldProps) {
  return (
    <div className={styles.field}>
      <label htmlFor={controlId} className={styles.label}>
        {label}
      </label>
      {children}
      {hint && <span className={styles.hint}>{hint}</span>}
      {errors?.map((message) => (
        <p key={message} id={fieldErrorId(controlId)} className={styles.error}>
          {message}
        </p>
      ))}
    </div>
  );
}

/** aria-атрибуты поля с ошибкой: экранный диктор прочитает текст ошибки вместе с полем. */
export function invalidProps(controlId: string, errors?: string[]) {
  return errors?.length ? { "aria-invalid": true, "aria-describedby": fieldErrorId(controlId) } : {};
}
