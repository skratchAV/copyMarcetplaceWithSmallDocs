"use client";

import Link from "next/link";
import { useActionState } from "react";
import { register } from "@/lib/actions/auth";
import type { FormState } from "@/lib/api/types";
import { AuthField } from "./AuthField";
import styles from "./AuthForm.module.css";

const INITIAL_STATE: FormState = { errors: {} };

export function RegisterForm({ next }: { next: string }) {
  const [state, formAction, pending] = useActionState(register, INITIAL_STATE);
  const loginHref = next === "/" ? "/login" : `/login?next=${encodeURIComponent(next)}`;

  return (
    <div className={styles.card}>
      <h1 className={styles.title}>Регистрация</h1>
      <form action={formAction} className={styles.form}>
        <input type="hidden" name="next" value={next} />
        {state.errors.form && <div className={styles.formError}>{state.errors.form[0]}</div>}
        <AuthField
          name="name"
          label="Имя"
          autoComplete="name"
          defaultValue={state.values?.name}
          errors={state.errors.name}
          required
        />
        <AuthField
          name="email"
          label="Email"
          type="email"
          autoComplete="email"
          defaultValue={state.values?.email}
          errors={state.errors.email}
          required
        />
        <AuthField
          name="phone"
          label="Телефон"
          type="tel"
          autoComplete="tel"
          hint="+373XXXXXXXX"
          defaultValue={state.values?.phone}
          errors={state.errors.phone}
          required
        />
        <AuthField
          name="password"
          label="Пароль"
          type="password"
          autoComplete="new-password"
          errors={state.errors.password}
          required
        />
        <AuthField
          name="password_confirmation"
          label="Повторите пароль"
          type="password"
          autoComplete="new-password"
          errors={state.errors.password_confirmation}
          required
        />
        <button type="submit" className={styles.submit} disabled={pending}>
          Зарегистрироваться
        </button>
      </form>
      <p className={styles.switch}>
        Уже есть аккаунт? <Link href={loginHref}>Войти</Link>
      </p>
    </div>
  );
}
