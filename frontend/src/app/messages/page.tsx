import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ListingCover } from "@/components/ListingCover";
import { LoadingBlock } from "@/components/LoadingBlock";
import { Pagination } from "@/components/Pagination";
import { getConversations } from "@/lib/api/messaging";
import type { ConversationSummary } from "@/lib/api/types";
import { readParam } from "@/lib/catalogSearchParams";
import { formatDate } from "@/lib/format";
import { requireViewer } from "@/lib/session";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Сообщения" };

const DELETED_LISTING_TITLE = "Объявление удалено";

export default function MessagesPage({ searchParams }: PageProps<"/messages">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Inbox searchParams={searchParams} />
    </Suspense>
  );
}

async function Inbox({ searchParams }: Pick<PageProps<"/messages">, "searchParams">) {
  const { token } = await requireViewer("/messages");
  const query = await searchParams;
  const page = Math.max(1, Number.parseInt(readParam(query, "page"), 10) || 1);
  const result = await getConversations(token, page);

  return (
    <>
      <h1>Сообщения</h1>
      {result.data.length === 0 ? (
        <p className={styles.empty}>Сообщений пока нет</p>
      ) : (
        <ul className={styles.list}>
          {result.data.map((conversation) => (
            <ConversationRow key={conversation.id} conversation={conversation} />
          ))}
        </ul>
      )}
      <Pagination path="/messages" currentPage={result.meta.current_page} lastPage={result.meta.last_page} searchParams={query} />
    </>
  );
}

function ConversationRow({ conversation }: { conversation: ConversationSummary }) {
  const title = conversation.listing.is_deleted ? DELETED_LISTING_TITLE : conversation.listing.title;

  return (
    <li>
      <Link href={`/messages/${conversation.id}`} className={styles.row}>
        <ListingCover src={conversation.listing.cover_url} alt={title} className={styles.cover} />
        <div className={styles.text}>
          <strong className={styles.title}>{title}</strong>
          <span className={styles.counterpart}>{conversation.counterpart.name}</span>
          {conversation.last_message && <span className={styles.preview}>{conversation.last_message.body}</span>}
        </div>
        <div className={styles.meta}>
          {conversation.last_message && <time dateTime={conversation.last_message.created_at}>{formatDate(conversation.last_message.created_at)}</time>}
          {conversation.unread_count > 0 && <span className={styles.badge}>{conversation.unread_count}</span>}
        </div>
      </Link>
    </li>
  );
}
