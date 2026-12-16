import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ConversationThread } from "@/components/chat/ConversationThread";
import { ListingCover } from "@/components/ListingCover";
import { LoadingBlock } from "@/components/LoadingBlock";
import { ApiError } from "@/lib/api/client";
import { getConversation } from "@/lib/api/messaging";
import { requireViewer } from "@/lib/session";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Диалог" };

const DELETED_LISTING_TITLE = "Объявление удалено";

export default function ConversationPage({ params }: PageProps<"/messages/[id]">) {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Conversation params={params} />
    </Suspense>
  );
}

async function Conversation({ params }: Pick<PageProps<"/messages/[id]">, "params">) {
  const { id } = await params;
  const { token } = await requireViewer(`/messages/${id}`);
  const conversation = await getConversation(token, id).catch(notFoundOnMissing);
  const { listing } = conversation;

  return (
    <>
      <Link href="/messages" className={styles.back}>
        ← Все сообщения
      </Link>
      <div className={styles.listing}>
        <ListingCover
          src={listing.cover_url}
          alt={listing.is_deleted ? DELETED_LISTING_TITLE : listing.title}
          className={styles.cover}
        />
        <div className={styles.text}>
          {listing.is_deleted ? (
            <strong>{DELETED_LISTING_TITLE}</strong>
          ) : (
            <Link href={`/listings/${listing.id}`} className={styles.listingLink}>
              {listing.title}
            </Link>
          )}
          <span className={styles.counterpart}>{conversation.counterpart.name}</span>
        </div>
      </div>
      <ConversationThread
        key={conversation.id}
        conversationId={conversation.id}
        initialMessages={conversation.messages}
        initialCanReply={conversation.can_reply}
      />
    </>
  );
}

function notFoundOnMissing(error: unknown): never {
  if (error instanceof ApiError && error.isNotFound) notFound();
  throw error;
}
