import { ApiError } from "@/lib/api/client";

export const UNEXPECTED_ERROR = "Не удалось выполнить запрос, попробуйте ещё раз";

/** Бэк отвечает ошибками проверки по-английски; самые частые из них показываем по-русски. */
const RUSSIAN_MESSAGES: [RegExp, string][] = [
  [/[Ff]ield (is )?required/, "Обязательное поле"],
  [/has already been taken/, "Уже используется другим пользователем"],
  [/password is incorrect/, "Неверный текущий пароль"],
  [/valid email/, "Неверный формат email"],
  [/should match pattern/, "Неверный формат"],
  [/at most (\d+) characters/, "Не длиннее $1 символов"],
  [/at least 1 character/, "Обязательное поле"],
  [/must be a number|valid integer/, "Введите число"],
  [/selected .* is invalid/, "Выберите значение из списка"],
  [/only be placed in an active category/, "В этой рубрике нельзя разместить объявление"],
];

function inRussian(message: string): string {
  for (const [pattern, replacement] of RUSSIAN_MESSAGES) {
    if (pattern.test(message)) return message.replace(new RegExp(`^.*${pattern.source}.*$`), replacement);
  }
  return message;
}

/** Ошибки проверки полей из ответа 422 или общая ошибка формы для любого другого сбоя. */
export function formErrorsFrom(error: unknown): Record<string, string[]> {
  if (error instanceof ApiError && error.isValidationError) {
    const errors = (error.payload as { errors?: Record<string, string[]> } | null)?.errors;
    if (errors) {
      return Object.fromEntries(
        Object.entries(errors).map(([field, messages]) => [field, [...new Set(messages.map(inRussian))]]),
      );
    }
  }
  return { form: [UNEXPECTED_ERROR] };
}
