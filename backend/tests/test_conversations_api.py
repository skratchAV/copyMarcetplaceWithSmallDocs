from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ListingStatus
from app.models import Conversation, Listing, Message, User
from tests.factories import make_listing, make_token, make_user


async def signed_in(session: AsyncSession, user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {await make_token(session, user)}"}


async def write_to_listing(client: AsyncClient, headers: dict[str, str], listing: Listing, body: str):
    return await client.post(f"/api/listings/{listing.id}/messages", json={"body": body}, headers=headers)


async def test_buyer_starts_conversation_and_seller_sees_it_unread(client: AsyncClient, session: AsyncSession) -> None:
    seller, buyer = await make_user(session), await make_user(session)
    listing = await make_listing(session, author=seller)
    buyer_headers, seller_headers = await signed_in(session, buyer), await signed_in(session, seller)

    response = await write_to_listing(client, buyer_headers, listing, "Здравствуйте")

    assert response.status_code == 201
    assert response.json()["data"]["role"] == "buyer"
    inbox = (await client.get("/api/conversations", headers=seller_headers)).json()
    assert inbox["meta"]["total"] == 1
    conversation = inbox["data"][0]
    assert conversation["role"] == "seller"
    assert conversation["unread_count"] == 1
    assert conversation["last_message"]["is_mine"] is False
    assert conversation["last_message"]["body"] == "Здравствуйте"
    assert conversation["counterpart"]["id"] == buyer.id
    assert conversation["listing"]["id"] == listing.id
    assert conversation["can_reply"] is True
    profile = (await client.get("/api/me", headers=seller_headers)).json()["data"]
    assert profile["unread_messages_count"] == 1


async def test_second_message_to_same_listing_reuses_conversation(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)
    headers = await signed_in(session, await make_user(session))

    first = await write_to_listing(client, headers, listing, "Один")
    second = await write_to_listing(client, headers, listing, "Два")

    assert first.json()["data"]["id"] == second.json()["data"]["id"]
    detail = await client.get(f"/api/conversations/{first.json()['data']['id']}", headers=headers)
    assert [message["body"] for message in detail.json()["data"]["messages"]] == ["Один", "Два"]


async def test_author_cannot_message_own_listing(client: AsyncClient, session: AsyncSession) -> None:
    seller = await make_user(session)
    listing = await make_listing(session, author=seller)

    response = await write_to_listing(client, await signed_in(session, seller), listing, "Привет")

    assert response.status_code == 422
    assert "listing" in response.json()["errors"]


async def test_cannot_start_conversation_on_inactive_listing(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session, status=ListingStatus.SOLD)
    headers = await signed_in(session, await make_user(session))

    response = await write_to_listing(client, headers, listing, "Привет")

    assert response.status_code == 422
    assert "listing" in response.json()["errors"]


async def test_unknown_listing_is_404(client: AsyncClient, session: AsyncSession) -> None:
    headers = await signed_in(session, await make_user(session))

    response = await client.post("/api/listings/999/messages", json={"body": "Привет"}, headers=headers)

    assert response.status_code == 404


async def test_message_body_is_trimmed_and_limited(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)
    headers = await signed_in(session, await make_user(session))

    blank = await write_to_listing(client, headers, listing, "   ")
    too_long = await write_to_listing(client, headers, listing, "x" * 2001)
    padded = await write_to_listing(client, headers, listing, "  hi  ")

    assert blank.status_code == 422 and "body" in blank.json()["errors"]
    assert too_long.status_code == 422 and "body" in too_long.json()["errors"]
    assert padded.status_code == 201
    assert padded.json()["data"]["last_message"]["body"] == "hi"
    assert await session.scalar(select(Message.body)) == "hi"


async def start_conversation(client: AsyncClient, session: AsyncSession, bodies: list[str]):
    seller, buyer = await make_user(session), await make_user(session)
    listing = await make_listing(session, author=seller)
    buyer_headers = await signed_in(session, buyer)
    conversation_id = None
    for body in bodies:
        conversation_id = (await write_to_listing(client, buyer_headers, listing, body)).json()["data"]["id"]
    return listing, conversation_id, buyer_headers, await signed_in(session, seller)


async def test_outsider_gets_404_for_foreign_conversation(client: AsyncClient, session: AsyncSession) -> None:
    _, conversation_id, _, _ = await start_conversation(client, session, ["Привет"])
    outsider = await signed_in(session, await make_user(session))
    path = f"/api/conversations/{conversation_id}"

    assert (await client.get(path, headers=outsider)).status_code == 404
    assert (await client.get(f"{path}/messages", headers=outsider)).status_code == 404
    assert (await client.post(f"{path}/messages", json={"body": "Эй"}, headers=outsider)).status_code == 404
    assert (await client.post(f"{path}/read", headers=outsider)).status_code == 404
    assert (await client.get("/api/conversations/not-a-number", headers=outsider)).status_code == 404
    assert (await client.get("/api/conversations/999", headers=outsider)).status_code == 404


async def test_reply_rejected_after_listing_deactivated(client: AsyncClient, session: AsyncSession) -> None:
    listing, conversation_id, buyer_headers, seller_headers = await start_conversation(client, session, ["Привет"])
    stored = await session.get(Listing, listing.id)
    stored.status = ListingStatus.SOLD
    await session.commit()
    path = f"/api/conversations/{conversation_id}"

    reply = await client.post(f"{path}/messages", json={"body": "Ещё актуально?"}, headers=buyer_headers)
    detail = await client.get(path, headers=seller_headers)

    assert reply.status_code == 422
    assert reply.json()["errors"]["body"] == ["The listing is no longer active."]
    assert detail.json()["data"]["can_reply"] is False
    assert len(detail.json()["data"]["messages"]) == 1


async def test_reply_rejected_after_listing_deleted(client: AsyncClient, session: AsyncSession) -> None:
    listing, conversation_id, buyer_headers, _ = await start_conversation(client, session, ["Привет"])
    stored = await session.get(Listing, listing.id)
    stored.deleted_at = datetime.now(UTC)
    await session.commit()
    path = f"/api/conversations/{conversation_id}"

    reply = await client.post(f"{path}/messages", json={"body": "Ещё актуально?"}, headers=buyer_headers)
    detail = await client.get(path, headers=buyer_headers)

    assert reply.status_code == 422
    assert detail.json()["data"]["can_reply"] is False
    assert detail.json()["data"]["listing"]["is_deleted"] is True


async def test_participant_replies_in_conversation(client: AsyncClient, session: AsyncSession) -> None:
    _, conversation_id, _, seller_headers = await start_conversation(client, session, ["Привет"])

    reply = await client.post(
        f"/api/conversations/{conversation_id}/messages", json={"body": "  Добрый день "}, headers=seller_headers
    )

    assert reply.status_code == 201
    assert reply.json()["data"]["body"] == "Добрый день"
    assert reply.json()["data"]["is_mine"] is True


async def test_polling_returns_only_newer_messages(client: AsyncClient, session: AsyncSession) -> None:
    _, conversation_id, buyer_headers, _ = await start_conversation(client, session, ["Раз", "Два", "Три"])
    path = f"/api/conversations/{conversation_id}"
    messages = (await client.get(path, headers=buyer_headers)).json()["data"]["messages"]

    newer = await client.get(f"{path}/messages", params={"after_id": messages[0]["id"]}, headers=buyer_headers)

    assert [message["body"] for message in newer.json()["data"]] == ["Два", "Три"]


async def test_read_marks_only_incoming_messages(client: AsyncClient, session: AsyncSession) -> None:
    _, conversation_id, buyer_headers, seller_headers = await start_conversation(client, session, ["Привет"])
    path = f"/api/conversations/{conversation_id}"
    await client.post(f"{path}/messages", json={"body": "Добрый день"}, headers=seller_headers)

    read = await client.post(f"{path}/read", headers=seller_headers)

    assert read.status_code == 204
    seller_view = (await client.get("/api/conversations", headers=seller_headers)).json()["data"][0]
    buyer_view = (await client.get("/api/conversations", headers=buyer_headers)).json()["data"][0]
    assert seller_view["unread_count"] == 0
    assert buyer_view["unread_count"] == 1
    assert (await client.get("/api/me", headers=seller_headers)).json()["data"]["unread_messages_count"] == 0
    assert (await client.get("/api/me", headers=buyer_headers)).json()["data"]["unread_messages_count"] == 1


async def test_conversations_are_ordered_by_latest_message(client: AsyncClient, session: AsyncSession) -> None:
    buyer = await make_user(session)
    headers = await signed_in(session, buyer)
    first, second = await make_listing(session), await make_listing(session)
    first_id = (await write_to_listing(client, headers, first, "a")).json()["data"]["id"]
    second_id = (await write_to_listing(client, headers, second, "b")).json()["data"]["id"]
    await write_to_listing(client, headers, first, "c")

    inbox = (await client.get("/api/conversations", headers=headers)).json()["data"]

    assert [item["id"] for item in inbox] == [first_id, second_id]
    assert inbox[0]["last_message"]["body"] == "c"


async def test_message_rate_is_limited(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)
    headers = await signed_in(session, await make_user(session))

    statuses = [(await write_to_listing(client, headers, listing, "hi")).status_code for _ in range(31)]

    assert statuses[:30] == [201] * 30
    assert statuses[30] == 429


async def test_guest_gets_401(client: AsyncClient) -> None:
    assert (await client.get("/api/conversations")).status_code == 401


async def test_oversized_after_id_is_422(client: AsyncClient, session: AsyncSession) -> None:
    _, conversation_id, buyer_headers, _ = await start_conversation(client, session, ["Раз"])

    response = await client.get(
        f"/api/conversations/{conversation_id}/messages", params={"after_id": "99999999999999999999"}, headers=buyer_headers
    )

    assert response.status_code == 422
