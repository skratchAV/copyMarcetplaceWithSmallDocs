"""Переписка покупателя с автором объявления; все маршруты — только для вошедших."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app import presenters
from app.api.listings import LISTING_ID
from app.auth import CurrentUser
from app.database import DbSession
from app.errors import ErrorBag
from app.messaging import conversations as messaging
from app.models import Conversation, Listing
from app.pagination import page_number, paginate, paginated_payload
from app.rate_limit import limit_message_attempts
from app.request_input import read_json_object

CONVERSATIONS_PER_PAGE = 20
MAX_MESSAGE_LENGTH = 2000
MAX_ID = 2**63 - 1

router = APIRouter()


class MessageInput(BaseModel):
    body: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)


async def _read_body(request: Request) -> str:
    bag = ErrorBag()
    message = bag.parse(MessageInput, await read_json_object(request))
    bag.raise_if_any()
    return message.body


@router.post(
    "/listings/{listing_id}/messages",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_message_attempts)],
)
async def message_listing_author(
    listing_id: str, request: Request, session: DbSession, buyer: CurrentUser
) -> dict[str, Any]:
    listing = None
    if LISTING_ID.fullmatch(listing_id):
        listing = await session.scalar(select(Listing).where(Listing.id == int(listing_id), Listing.not_deleted()))
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    body = await _read_body(request)
    conversation = await messaging.start_or_continue(session, buyer, listing, body)
    [summary] = await messaging.conversation_summaries(session, buyer, [conversation])
    return {"data": summary}


@router.get("/conversations")
async def list_conversations(request: Request, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    query = (
        select(Conversation)
        .where(messaging.involving(user))
        .order_by(messaging.latest_message_id().desc(), Conversation.id.desc())
        .options(*messaging.WITH_PARTIES)
    )
    page = await paginate(
        session, query, page_number(request.query_params.get("page")), CONVERSATIONS_PER_PAGE
    )
    return paginated_payload(request, page, await messaging.conversation_summaries(session, user, page.items))


@router.get("/conversations/{conversation_id}")
async def show_conversation(conversation_id: str, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    conversation = await messaging.find_participant_conversation(session, user, conversation_id)
    [summary] = await messaging.conversation_summaries(session, user, [conversation])
    history = await messaging.messages_after(session, conversation, after_id=0)
    return {"data": {**summary, "messages": [presenters.chat_message(message, user.id) for message in history]}}


@router.get("/conversations/{conversation_id}/messages")
async def poll_messages(
    conversation_id: str, session: DbSession, user: CurrentUser, after_id: Annotated[int, Query(ge=0, le=MAX_ID)] = 0
) -> dict[str, Any]:
    conversation = await messaging.find_participant_conversation(session, user, conversation_id)
    newer = await messaging.messages_after(session, conversation, after_id)
    return {"data": [presenters.chat_message(message, user.id) for message in newer]}


@router.post(
    "/conversations/{conversation_id}/messages",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_message_attempts)],
)
async def reply(conversation_id: str, request: Request, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    conversation = await messaging.find_participant_conversation(session, user, conversation_id)
    body = await _read_body(request)
    message = await messaging.add_reply(session, conversation, user, body)
    return {"data": presenters.chat_message(message, user.id)}


@router.post("/conversations/{conversation_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(conversation_id: str, session: DbSession, user: CurrentUser) -> Response:
    conversation = await messaging.find_participant_conversation(session, user, conversation_id)
    await messaging.mark_incoming_read(session, conversation, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
