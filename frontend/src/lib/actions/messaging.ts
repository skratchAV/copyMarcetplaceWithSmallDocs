"use server";

import { redirect } from "next/navigation";
import { getConversation } from "@/lib/api/messaging";
import { ApiError, requestApi } from "@/lib/api/client";
import type { ChatMessage, ConversationSummary, FormState } from "@/lib/api/types";
import { getSessionToken } from "@/lib/session";

const TOO_MANY_MESSAGES = "Слишком много сообщений, попробуйте через минуту";
const UNEXPECTED_ERROR = "Не удалось отправить сообщение, попробуйте ещё раз";
const INVALID_BODY = "Сообщение должно содержать от 1 до 2000 символов";
const LISTING_INACTIVE = "Объявление больше не активно";

function isPositiveId(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value > 0;
}

function isCursor(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

export type SendResult = { message: ChatMessage } | { unauthenticated: true } | { error: string; canReply: boolean };
export type PollResult = { unauthenticated: true } | { messages: ChatMessage[]; markedRead: boolean };

export async function startConversation(listingId: number, _prev: FormState, formData: FormData): Promise<FormState> {
  if (!isPositiveId(listingId)) return { errors: { form: [UNEXPECTED_ERROR] } };
  const token = await getSessionToken();
  if (!token) redirect(`/login?next=${encodeURIComponent(`/listings/${listingId}`)}`);

  const body = String(formData.get("body") ?? "");
  const values = { body };

  let conversationId: number;
  try {
    const { data } = await requestApi<{ data: ConversationSummary }>(`/listings/${listingId}/messages`, {
      method: "POST",
      token,
      body: { body },
    });
    conversationId = data.id;
  } catch (error) {
    if (error instanceof ApiError && error.isUnauthenticated) {
      redirect(`/login?next=${encodeURIComponent(`/listings/${listingId}`)}`);
    }
    if (error instanceof ApiError && error.isValidationError) {
      const errors = (error.payload as { errors?: Record<string, string[]> } | null)?.errors ?? {};
      return {
        errors: {
          ...(errors.body && { body: [INVALID_BODY] }),
          ...(errors.listing && { listing: [LISTING_INACTIVE] }),
        },
        values,
      };
    }
    const message = error instanceof ApiError && error.status === 429 ? TOO_MANY_MESSAGES : UNEXPECTED_ERROR;
    return { errors: { form: [message] }, values };
  }

  redirect(`/messages/${conversationId}`);
}

export async function sendMessage(conversationId: number, body: string): Promise<SendResult> {
  if (!isPositiveId(conversationId) || typeof body !== "string") return { error: UNEXPECTED_ERROR, canReply: true };
  const token = await getSessionToken();
  if (!token) return { unauthenticated: true };

  try {
    const { data } = await requestApi<{ data: ChatMessage }>(`/conversations/${conversationId}/messages`, {
      method: "POST",
      token,
      body: { body },
    });
    return { message: data };
  } catch (error) {
    if (error instanceof ApiError && error.isUnauthenticated) return { unauthenticated: true };
    if (error instanceof ApiError && error.isValidationError) return rejectedMessage(token, conversationId);
    if (error instanceof ApiError && error.status === 429) return { error: TOO_MANY_MESSAGES, canReply: true };
    return { error: UNEXPECTED_ERROR, canReply: true };
  }
}

/** Бэк отвечает 422 и на неверную длину, и на снятое объявление; различаем их по `can_reply` диалога. */
async function rejectedMessage(token: string, conversationId: number): Promise<SendResult> {
  const conversation = await getConversation(token, String(conversationId)).catch(() => null);
  if (conversation && !conversation.can_reply) return { error: LISTING_INACTIVE, canReply: false };
  return { error: INVALID_BODY, canReply: true };
}

/**
 * Забирает новые сообщения; входящие помечает прочитанными, если они пришли
 * или если `markRead` просит пометить уже показанные при открытии диалога.
 */
export async function pollMessages(conversationId: number, afterId: number, markRead: boolean): Promise<PollResult> {
  const nothingNew: PollResult = { messages: [], markedRead: false };
  if (!isPositiveId(conversationId) || !isCursor(afterId) || typeof markRead !== "boolean") return nothingNew;
  const token = await getSessionToken();
  if (!token) return { unauthenticated: true };

  let messages: ChatMessage[];
  try {
    const { data } = await requestApi<{ data: ChatMessage[] }>(`/conversations/${conversationId}/messages`, {
      token,
      query: new URLSearchParams({ after_id: String(afterId) }),
    });
    messages = data;
  } catch (error) {
    if (error instanceof ApiError && error.isUnauthenticated) return { unauthenticated: true };
    // Опрос повторится через интервал; сбой сети не должен ломать открытый диалог.
    return nothingNew;
  }

  if (!markRead && messages.every((message) => message.is_mine)) return { messages, markedRead: false };
  try {
    await requestApi(`/conversations/${conversationId}/read`, { method: "POST", token });
  } catch {
    // Сообщения уже получены; пометка повторится со следующим опросом, если придут новые.
    return { messages, markedRead: false };
  }
  return { messages, markedRead: true };
}
