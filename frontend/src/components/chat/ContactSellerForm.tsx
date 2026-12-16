"use client";

import { useActionState } from "react";
import { startConversation } from "@/lib/actions/messaging";
import type { FormState } from "@/lib/api/types";
import styles from "./ContactSellerForm.module.css";

const INITIAL_STATE: FormState = { errors: {} };
const MAX_MESSAGE_LENGTH = 2000;

export function ContactSellerForm({ listingId }: { listingId: number }) {
  const [state, formAction, pending] = useActionState(startConversation.bind(null, listingId), INITIAL_STATE);
  const fieldErrors = [...(state.errors.body ?? []), ...(state.errors.listing ?? [])];

  return (
    <form action={formAction} className={styles.form}>
      <h2>Написать продавцу</h2>
      {state.errors.form && <div className={styles.formError}>{state.errors.form[0]}</div>}
      <label htmlFor="contact-body" className={styles.label}>
        Сообщение
      </label>
      <textarea
        id="contact-body"
        name="body"
        rows={4}
        maxLength={MAX_MESSAGE_LENGTH}
        defaultValue={state.values?.body}
        className={styles.textarea}
        aria-invalid={fieldErrors.length > 0 ? true : undefined}
        aria-describedby={fieldErrors.length > 0 ? "contact-body-error" : undefined}
        required
      />
      {fieldErrors.map((message) => (
        <p key={message} id="contact-body-error" className={styles.error}>
          {message}
        </p>
      ))}
      <button type="submit" className={styles.submit} disabled={pending}>
        Отправить
      </button>
    </form>
  );
}
