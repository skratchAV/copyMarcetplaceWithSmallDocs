"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { ApiError, requestApi } from "@/lib/api/client";
import type { FormState } from "@/lib/api/types";
import { formErrorsFrom } from "@/lib/apiFormErrors";
import { getSessionToken } from "@/lib/session";

export type ProfileFormState = FormState & { saved?: boolean };

const LOGIN_PATH = `/login?next=${encodeURIComponent("/account")}`;
const PROFILE_FIELDS = ["name", "email", "phone"] as const;

export async function updateProfile(_prev: ProfileFormState, formData: FormData): Promise<ProfileFormState> {
  const token = await getSessionToken();
  if (!token) redirect(LOGIN_PATH);

  const values = Object.fromEntries(PROFILE_FIELDS.map((name) => [name, String(formData.get(name) ?? "")]));
  const currentPassword = String(formData.get("current_password") ?? "");
  const body = currentPassword ? { ...values, current_password: currentPassword } : values;

  let unauthenticated = false;
  try {
    await requestApi("/me", { method: "PATCH", token, body });
  } catch (error) {
    if (!(error instanceof ApiError && error.isUnauthenticated)) return { errors: formErrorsFrom(error), values };
    unauthenticated = true;
  }
  // redirect бросает исключение, поэтому вызывается вне try, иначе catch его проглотил бы.
  if (unauthenticated) redirect(LOGIN_PATH);

  // Имя в шапке берётся из профиля, поэтому страницу перерисовываем с новыми данными.
  refresh();
  return { errors: {}, values, saved: true };
}
