"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, useTransition } from "react";
import { pollMessages, sendMessage } from "@/lib/actions/messaging";
import type { ChatMessage } from "@/lib/api/types";
import styles from "./ConversationThread.module.css";

const POLL_INTERVAL_MS = 4000;
const MAX_MESSAGE_LENGTH = 2000;
const LISTING_INACTIVE = "Объявление больше не активно";

const timeFormat = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

type ConversationThreadProps = { conversationId: number; initialMessages: ChatMessage[]; initialCanReply: boolean };

function mergeById(current: ChatMessage[], incoming: ChatMessage[]): ChatMessage[] {
  const knownIds = new Set(current.map((message) => message.id));
  const fresh = incoming.filter((message) => !knownIds.has(message.id));
  return fresh.length > 0 ? [...current, ...fresh].sort((a, b) => a.id - b.id) : current;
}

export function ConversationThread({ conversationId, initialMessages, initialCanReply }: ConversationThreadProps) {
  const router = useRouter();
  const [messages, setMessages] = useState(initialMessages);
  const [canReply, setCanReply] = useState(initialCanReply);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sending, startSending] = useTransition();
  // Курсор двигают только сообщения, полученные опросом: собственное отправленное
  // может обогнать сообщение собеседника, и тогда курсор пропустил бы его навсегда.
  const cursorRef = useRef(initialMessages.at(-1)?.id ?? 0);
  const pollingRef = useRef(false);
  const needsMarkReadRef = useRef(true);
  const listRef = useRef<HTMLUListElement>(null);
  const loginPath = `/login?next=${encodeURIComponent(`/messages/${conversationId}`)}`;

  const lastId = messages.at(-1)?.id ?? 0;
  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight;
  }, [lastId]);

  const fetchNewMessages = useCallback(async () => {
    if (pollingRef.current) return;
    pollingRef.current = true;
    try {
      const result = await pollMessages(conversationId, cursorRef.current, needsMarkReadRef.current);
      if ("unauthenticated" in result) {
        router.replace(loginPath);
        return;
      }
      const { messages: incoming, markedRead } = result;
      if (incoming.length > 0) {
        cursorRef.current = Math.max(cursorRef.current, ...incoming.map((message) => message.id));
        setMessages((current) => mergeById(current, incoming));
      }
      if (markedRead) needsMarkReadRef.current = false;
      else if (incoming.some((message) => !message.is_mine)) needsMarkReadRef.current = true;
      // Счётчик непрочитанных в шапке живёт в корневом layout и сам не обновится.
      if (markedRead) router.refresh();
    } finally {
      pollingRef.current = false;
    }
  }, [conversationId, loginPath, router]);

  useEffect(() => {
    const pollWhileVisible = () => {
      if (document.visibilityState === "visible") void fetchNewMessages();
    };
    pollWhileVisible();
    const timer = setInterval(pollWhileVisible, POLL_INTERVAL_MS);
    document.addEventListener("visibilitychange", pollWhileVisible);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", pollWhileVisible);
    };
  }, [fetchNewMessages]);

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = draft.trim();
    if (!body) return;

    startSending(async () => {
      const result = await sendMessage(conversationId, body);
      if ("unauthenticated" in result) {
        router.replace(loginPath);
        return;
      }
      if ("message" in result) {
        setMessages((current) => mergeById(current, [result.message]));
        setDraft("");
        setError(null);
        void fetchNewMessages();
        return;
      }
      setCanReply(result.canReply);
      setError(result.error);
    });
  }

  return (
    <div className={styles.thread}>
      <ul ref={listRef} className={styles.messages} aria-live="polite">
        {messages.map((message) => (
          <li key={message.id} className={`${styles.message} ${message.is_mine ? styles.mine : styles.theirs}`}>
            <p className={styles.body}>{message.body}</p>
            <time className={styles.time} dateTime={message.created_at}>
              {timeFormat.format(new Date(message.created_at))}
            </time>
          </li>
        ))}
      </ul>

      {canReply ? (
        <form onSubmit={submit} className={styles.composer}>
          {error && <p className={styles.error}>{error}</p>}
          <label htmlFor="reply-body" className={styles.visuallyHidden}>
            Ваше сообщение
          </label>
          <textarea
            id="reply-body"
            rows={3}
            maxLength={MAX_MESSAGE_LENGTH}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            className={styles.textarea}
            placeholder="Напишите сообщение"
          />
          <button type="submit" className={styles.submit} disabled={sending || draft.trim() === ""}>
            Отправить
          </button>
        </form>
      ) : (
        <p className={styles.inactive} role="status">
          {LISTING_INACTIVE}
        </p>
      )}
    </div>
  );
}
