"use client";

import { useActionState } from "react";
import { FormField, invalidProps } from "@/components/form/FormField";
import styles from "@/components/form/Form.module.css";
import { type ProfileFormState, updateProfile } from "@/lib/actions/account";
import type { CurrentUser } from "@/lib/api/types";

const INITIAL_STATE: ProfileFormState = { errors: {} };

export function ProfileForm({ viewer }: { viewer: CurrentUser }) {
  const [state, formAction, pending] = useActionState(updateProfile, INITIAL_STATE);
  const values = state.values ?? { name: viewer.name, email: viewer.email, phone: viewer.phone };
  const { errors } = state;

  return (
    <form action={formAction} className={styles.form}>
      {errors.form && <div className={styles.formError}>{errors.form[0]}</div>}
      {state.saved && (
        <div className={styles.success} role="status">
          Данные сохранены
        </div>
      )}
      <FormField controlId="name" label="Имя" errors={errors.name}>
        <input
          id="name"
          name="name"
          className={styles.control}
          autoComplete="name"
          defaultValue={values.name}
          required
          {...invalidProps("name", errors.name)}
        />
      </FormField>
      <FormField controlId="email" label="Email" errors={errors.email}>
        <input
          id="email"
          name="email"
          type="email"
          className={styles.control}
          autoComplete="email"
          defaultValue={values.email}
          required
          {...invalidProps("email", errors.email)}
        />
      </FormField>
      <FormField controlId="phone" label="Телефон" hint="+373XXXXXXXX" errors={errors.phone}>
        <input
          id="phone"
          name="phone"
          type="tel"
          className={styles.control}
          autoComplete="tel"
          defaultValue={values.phone}
          required
          {...invalidProps("phone", errors.phone)}
        />
      </FormField>
      <FormField
        controlId="current_password"
        label="Текущий пароль"
        hint="Нужен только при смене email или телефона — по ним выполняется вход"
        errors={errors.current_password}
      >
        <input
          id="current_password"
          name="current_password"
          type="password"
          className={styles.control}
          autoComplete="current-password"
          {...invalidProps("current_password", errors.current_password)}
        />
      </FormField>
      <button type="submit" className={styles.submit} disabled={pending}>
        Сохранить
      </button>
    </form>
  );
}
