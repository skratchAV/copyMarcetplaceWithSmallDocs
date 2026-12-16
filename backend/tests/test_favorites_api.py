from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ListingStatus
from app.models import Favorite, Listing, User
from tests.factories import make_listing, make_token, make_user


async def signed_in(session: AsyncSession, user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {await make_token(session, user)}"}


async def favorite_count(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(Favorite))


async def test_user_adds_and_removes_favorite(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)
    headers = await signed_in(session, await make_user(session))

    added = await client.put(f"/api/favorites/{listing.id}", headers=headers)

    assert added.status_code == 204
    shown = (await client.get("/api/favorites", headers=headers)).json()["data"]
    assert [item["id"] for item in shown] == [listing.id]
    assert shown[0]["is_favorite"] is True
    assert shown[0]["is_available"] is True
    removed = await client.delete(f"/api/favorites/{listing.id}", headers=headers)
    assert removed.status_code == 204
    assert (await client.get("/api/favorites", headers=headers)).json()["data"] == []


async def test_adding_twice_and_removing_missing_are_idempotent(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)
    headers = await signed_in(session, await make_user(session))

    first = await client.put(f"/api/favorites/{listing.id}", headers=headers)
    second = await client.put(f"/api/favorites/{listing.id}", headers=headers)

    assert (first.status_code, second.status_code) == (204, 204)
    assert await favorite_count(session) == 1
    assert (await client.delete("/api/favorites/999999", headers=headers)).status_code == 204


async def test_cannot_favorite_own_listing(client: AsyncClient, session: AsyncSession) -> None:
    author = await make_user(session)
    listing = await make_listing(session, author=author)

    response = await client.put(f"/api/favorites/{listing.id}", headers=await signed_in(session, author))

    assert response.status_code == 422
    assert "listing" in response.json()["errors"]
    assert await favorite_count(session) == 0


async def test_cannot_favorite_hidden_listing(client: AsyncClient, session: AsyncSession) -> None:
    headers = await signed_in(session, await make_user(session))
    draft = await make_listing(session, status=ListingStatus.DRAFT, published_at=None, expires_at=None)
    deleted = await make_listing(session, deleted_at=datetime.now(UTC))

    for listing_id in (draft.id, deleted.id, 999999, "abc"):
        assert (await client.put(f"/api/favorites/{listing_id}", headers=headers)).status_code == 404
    assert await favorite_count(session) == 0


async def test_favorites_list_marks_unavailable_and_skips_deleted(client: AsyncClient, session: AsyncSession) -> None:
    headers = await signed_in(session, await make_user(session))
    active, sold, removed = [await make_listing(session) for _ in range(3)]
    for listing in (active, sold, removed):
        await client.put(f"/api/favorites/{listing.id}", headers=headers)
    sold.status = ListingStatus.SOLD
    removed.deleted_at = datetime.now(UTC)
    await session.commit()

    shown = (await client.get("/api/favorites", headers=headers)).json()["data"]

    assert [(item["id"], item["is_available"]) for item in shown] == [(sold.id, False), (active.id, True)]


async def test_catalog_and_card_show_is_favorite_for_viewer(client: AsyncClient, session: AsyncSession) -> None:
    author = await make_user(session)
    liked, other = await make_listing(session, author=author), await make_listing(session, author=author)
    headers = await signed_in(session, await make_user(session))
    await client.put(f"/api/favorites/{liked.id}", headers=headers)

    def flags(response) -> dict[int, bool]:
        return {item["id"]: item["is_favorite"] for item in response.json()["data"]}

    assert flags(await client.get("/api/listings", headers=headers)) == {liked.id: True, other.id: False}
    guest_catalog = await client.get("/api/listings")
    assert flags(guest_catalog) == {liked.id: False, other.id: False}
    assert {item["author_id"] for item in guest_catalog.json()["data"]} == {author.id}
    card = await client.get(f"/api/listings/{liked.id}", headers=headers)
    assert card.json()["data"]["is_favorite"] is True
    assert (await client.get(f"/api/listings/{liked.id}")).json()["data"]["is_favorite"] is False


async def test_guest_gets_401_on_favorites(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session)

    assert (await client.get("/api/favorites")).status_code == 401
    assert (await client.put(f"/api/favorites/{listing.id}")).status_code == 401
    assert (await client.delete(f"/api/favorites/{listing.id}")).status_code == 401
