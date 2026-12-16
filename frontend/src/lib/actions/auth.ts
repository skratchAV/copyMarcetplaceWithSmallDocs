"use server";

import { redirect } from "next/navigation";
import { ApiError, requestApi } from "@/lib/api/client";
import type { CurrentUser, FormState } from "@/lib/api/types";
import { safeNextPath } from "@/lib/safeNextPath";
import { clearSessionToken, getSessionToken, saveSessionToken } from "@/lib/session";

const TOO_MANY_ATTEMPTS = "Слишком много попыток, попробуйте через минуту";
const UNEXPECTED_ERROR = "Не удалось выполнить запрос, попробуйте ещё раз";

type AuthResponse = { token: string; user: CurrentUser };

const LOGIN_FIELDS = ["login"] as const;
const REGISTER_FIELDS = ["name", "email", "phone"] as const;

function readFields(formData: FormData, names: readonly string[]): Record<string, string> {
  return Object.fromEntries(names.map((name) => [name, String(formData.get(name) ?? "")]));
}

function failureState(error: unknown, values: Record<string, string>): FormState {
  if (error instanceof ApiError && error.isValidationError) {
    const errors = (error.payload as { errors?: Record<string, string[]> } | null)?.errors;
    return { errors: errors ?? { form: [UNEXPECTED_ERROR] }, values };
  }
  if (error instanceof ApiError && error.status === 429) {
    return { errors: { form: [TOO_MANY_ATTEMPTS] }, values };
  }
  return { errors: { form: [UNEXPECTED_ERROR] }, values };
}

async function authenticate(path: string, body: unknown, values: Record<string, string>, formData: FormData) {
  let response: AuthResponse;
  try {
    response = await requestApi<AuthResponse>(path, { method: "POST", body });
  } catch (error) {
    return failureState(error, values);
  }
  await saveSessionToken(response.token);
  redirect(safeNextPath(String(formData.get("next") ?? "")));
}

export async function login(_prev: FormState, formData: FormData): Promise<FormState> {
  const values = readFields(formData, LOGIN_FIELDS);
  return authenticate("/auth/login", { login: values.login, password: String(formData.get("password") ?? "") }, values, formData);
}

export async function register(_prev: FormState, formData: FormData): Promise<FormState> {
  const values = readFields(formData, REGISTER_FIELDS);
  const body = {
    ...values,
    password: String(formData.get("password") ?? ""),
    password_confirmation: String(formData.get("password_confirmation") ?? ""),
  };
  return authenticate("/auth/register", body, values, formData);
}

export async function logout(): Promise<void> {
  const token = await getSessionToken();
  if (token) {
    await requestApi("/auth/logout", { method: "POST", token }).catch(() => undefined);
  }
  await clearSessionToken();
  redirect("/");
}
