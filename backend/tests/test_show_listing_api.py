from datetime import UTC, datetime
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Listing, ListingAttributeValue
from tests.factories import DRAFT, make_attribute, make_image, make_listing, make_token, make_user


async def views_of(session: AsyncSession, listing: Listing) -> int:
    await session.refresh(listing)
    return listing.views_count


async def test_card_shows_listing_with_attributes_images_and_public_author(
    client: AsyncClient, session: AsyncSession
) -> None:
    listing = await make_listing(session, views_count=0)
    await make_image(session, listing, path="listings/cover.jpg")
    mileage = await make_attribute(session, slug="mileage", unit="km")
    session.add(ListingAttributeValue(listing_id=listing.id, listing_attribute_id=mileage.id, value_number=Decimal(120000)))
    await session.commit()
    updated_before_view = listing.updated_at

    response = await client.get(f"/api/listings/{listing.id}")

    assert response.status_code == 200
    card = response.json()["data"]
    assert card["title"] == listing.title
    assert card["attributes"][0]["slug"] == "mileage"
    assert card["attributes"][0]["value"] == 120000
    assert card["images"][0]["url"].endswith("listings/cover.jpg")
    assert set(card["author"]) == {"id", "name", "member_since"}
    assert card["views_count"] == 1
    assert await views_of(session, listing) == 1
    assert listing.updated_at == updated_before_view


async def test_unpublished_listing_is_hidden_from_visitors(client: AsyncClient, session: AsyncSession) -> None:
    draft = await make_listing(session, **DRAFT)

    assert (await client.get(f"/api/listings/{draft.id}")).status_code == 404


async def test_author_sees_own_draft_without_counting_a_view(client: AsyncClient, session: AsyncSession) -> None:
    author = await make_user(session)
    draft = await make_listing(session, author=author, **DRAFT)
    token = await make_token(session, author)

    response = await client.get(f"/api/listings/{draft.id}", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "draft"
    assert await views_of(session, draft) == 0


async def test_non_numeric_or_oversized_id_is_not_found(client: AsyncClient) -> None:
    for listing_id in ("abc", "99999999999999999999"):
        assert (await client.get(f"/api/listings/{listing_id}")).status_code == 404


async def test_deleted_listing_is_not_found(client: AsyncClient, session: AsyncSession) -> None:
    listing = await make_listing(session, deleted_at=datetime.now(UTC))

    assert (await client.get(f"/api/listings/{listing.id}")).status_code == 404
