"use client";

import Link from "next/link";
import { useActionState } from "react";
import { login } from "@/lib/actions/auth";
import type { FormState } from "@/lib/api/types";
import { AuthField } from "./AuthField";
import styles from "./AuthForm.module.css";

const INITIAL_STATE: FormState = { errors: {} };

export function LoginForm({ next }: { next: string }) {
  const [state, formAction, pending] = useActionState(login, INITIAL_STATE);
  const registerHref = next === "/" ? "/register" : `/register?next=${encodeURIComponent(next)}`;

  return (
    <div className={styles.card}>
      <h1 className={styles.title}>Вход</h1>
      <form action={formAction} className={styles.form}>
        <input type="hidden" name="next" value={next} />
        {state.errors.form && <div className={styles.formError}>{state.errors.form[0]}</div>}
        <AuthField
          name="login"
          label="Email или телефон"
          autoComplete="username"
          defaultValue={state.values?.login}
          errors={state.errors.login}
          required
        />
        <AuthField
          name="password"
          label="Пароль"
          type="password"
          autoComplete="current-password"
          errors={state.errors.password}
          required
        />
        <button type="submit" className={styles.submit} disabled={pending}>
          Войти
        </button>
      </form>
      <p className={styles.switch}>
        Нет аккаунта? <Link href={registerHref}>Зарегистрироваться</Link>
      </p>
    </div>
  );
}
