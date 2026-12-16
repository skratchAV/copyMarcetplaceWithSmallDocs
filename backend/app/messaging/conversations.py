"""Переписка покупателя с автором объявления: диалоги, сообщения и непрочитанные."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app import presenters
from app.api.listings import LISTING_ID
from app.errors import InvalidInput
from app.models import Conversation, Listing, Message, User

CONVERSATION_NOT_FOUND = "Conversation not found."
LISTING_NOT_ACTIVE = "The listing is no longer active."

WITH_PARTIES = (
    selectinload(Conversation.listing).selectinload(Listing.images),
    joinedload(Conversation.buyer),
    joinedload(Conversation.seller),
)


def can_reply(listing: Listing, now: datetime) -> bool:
    return listing.is_visible_in_catalog(now)


def involving(user: User):
    return or_(Conversation.buyer_id == user.id, Conversation.seller_id == user.id)


def latest_message_at():
    """Время последнего сообщения; пустой диалог сортируется по времени создания."""
    last = select(func.max(Message.created_at)).where(Message.conversation_id == Conversation.id).scalar_subquery()
    return func.coalesce(last, Conversation.created_at)


async def start_or_continue(session: AsyncSession, buyer: User, listing: Listing, body: str) -> Conversation:
    if listing.user_id == buyer.id:
        raise InvalidInput({"listing": ["You cannot message your own listing."]})
    if not can_reply(listing, datetime.now(UTC)):
        raise InvalidInput({"listing": [LISTING_NOT_ACTIVE]})
    # Два одновременных первых сообщения не должны упереться в уникальность пары «объявление — покупатель».
    await session.execute(
        insert(Conversation)
        .values(listing_id=listing.id, buyer_id=buyer.id, seller_id=listing.user_id)
        .on_conflict_do_nothing(index_elements=["listing_id", "buyer_id"])
    )
    conversation = await session.scalar(
        select(Conversation)
        .where(Conversation.listing_id == listing.id, Conversation.buyer_id == buyer.id)
        .options(*WITH_PARTIES)
        .execution_options(populate_existing=True)
    )
    session.add(Message(conversation_id=conversation.id, sender_id=buyer.id, body=body))
    await session.commit()
    return conversation


async def find_participant_conversation(session: AsyncSession, user: User, conversation_id: str) -> Conversation:
    """Чужой диалог неотличим от несуществующего."""
    conversation = None
    if LISTING_ID.fullmatch(conversation_id):
        conversation = await session.scalar(
            select(Conversation)
            .where(Conversation.id == int(conversation_id), involving(user))
            .options(*WITH_PARTIES)
        )
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, CONVERSATION_NOT_FOUND)
    return conversation


async def add_reply(session: AsyncSession, conversation: Conversation, sender: User, body: str) -> Message:
    if not can_reply(conversation.listing, datetime.now(UTC)):
        raise InvalidInput({"body": [LISTING_NOT_ACTIVE]})
    message = Message(conversation_id=conversation.id, sender_id=sender.id, body=body)
    session.add(message)
    await session.commit()
    return message


async def mark_incoming_read(session: AsyncSession, conversation: Conversation, reader: User) -> None:
    await session.execute(
        update(Message)
        .where(Message.conversation_id == conversation.id, Message.sender_id != reader.id, Message.read_at.is_(None))
        .values(read_at=func.now(), updated_at=Message.updated_at)
    )
    await session.commit()


async def messages_after(session: AsyncSession, conversation: Conversation, after_id: int) -> Sequence[Message]:
    return (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id, Message.id > after_id)
            .order_by(Message.created_at, Message.id)
        )
    ).all()


async def unread_count_for(session: AsyncSession, user_id: int) -> int:
    return await session.scalar(
        select(func.count())
        .select_from(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            or_(Conversation.buyer_id == user_id, Conversation.seller_id == user_id),
            Message.sender_id != user_id,
            Message.read_at.is_(None),
        )
    )


async def conversation_summaries(
    session: AsyncSession, viewer: User, conversations: Sequence[Conversation]
) -> list[dict[str, Any]]:
    """Последнее сообщение и число непрочитанных всех диалогов страницы — двумя запросами, без N+1."""
    ids = [conversation.id for conversation in conversations]
    last_ids = (
        select(func.max(Message.id)).where(Message.conversation_id.in_(ids)).group_by(Message.conversation_id)
    )
    last_by_conversation = {
        message.conversation_id: message
        for message in await session.scalars(select(Message).where(Message.id.in_(last_ids)))
    }
    unread_by_conversation: dict[int, int] = defaultdict(int)
    unread_rows = await session.execute(
        select(Message.conversation_id, func.count())
        .where(Message.conversation_id.in_(ids), Message.sender_id != viewer.id, Message.read_at.is_(None))
        .group_by(Message.conversation_id)
    )
    for conversation_id, unread in unread_rows:
        unread_by_conversation[conversation_id] = unread
    now = datetime.now(UTC)
    return [
        presenters.conversation_summary(
            conversation,
            viewer.id,
            last_by_conversation.get(conversation.id),
            unread_by_conversation[conversation.id],
            now,
        )
        for conversation in conversations
    ]
