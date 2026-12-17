from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.catalog.similar_listings import SIMILAR_LISTINGS_LIMIT
from app.enums import Currency, OfferType
from app.models import Favorite, Listing
from tests.factories import DRAFT, make_category, make_listing, make_token, make_user
from tests.test_personalized_catalog_api import laptops


async def similar_ids(client: AsyncClient, listing: Listing, headers: dict[str, str] | None = None) -> list[int]:
    response = await client.get(f"/api/listings/{listing.id}/similar", headers=headers or {})
    assert response.status_code == 200
    return [item["id"] for item in response.json()["data"]]


async def test_only_visible_listings_of_the_same_category_except_itself(
    client: AsyncClient, session: AsyncSession
) -> None:
    category = await make_category(session)
    source = await make_listing(session, category=category)
    neighbour = await make_listing(session, category=category)
    await make_listing(session, category=category, **DRAFT)
    await make_listing(session, category=category, expires_at=datetime.now(UTC) - timedelta(days=1))
    await make_listing(session, category=category, deleted_at=datetime.now(UTC))
    await make_listing(session)

    assert await similar_ids(client, source) == [neighbour.id]


async def test_same_offer_type_and_brand_first_then_closest_price(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    source = await shop.listing(session, "Dell", 10_000)
    buy_dell = await shop.listing(session, "Dell", 10_000, offer_type=OfferType.BUY)
    acer_close = await shop.listing(session, "Acer", 10_500)
    dell_far = await shop.listing(session, "Dell", 40_000)
    dell_close_in_eur = await shop.listing(session, "Dell", 500, currency=Currency.EUR)
    dell_without_price = await shop.listing(session, "Dell", None)

    assert await similar_ids(client, source) == [
        dell_close_in_eur.id, dell_far.id, dell_without_price.id, acer_close.id, buy_dell.id
    ]


async def test_newest_first_when_source_has_no_price(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    source = await shop.listing(session, None, None)
    older = await shop.listing(session, None, 100)
    newer = await shop.listing(session, None, 90_000)

    assert await similar_ids(client, source) == [newer.id, older.id]


async def test_limited_and_does_not_count_views(client: AsyncClient, session: AsyncSession) -> None:
    category = await make_category(session)
    source = await make_listing(session, category=category, views_count=0)
    others = [await make_listing(session, category=category, views_count=0) for _ in range(SIMILAR_LISTINGS_LIMIT + 1)]

    assert len(await similar_ids(client, source)) == SIMILAR_LISTINGS_LIMIT
    for listing in (source, *others):
        await session.refresh(listing)
        assert listing.views_count == 0


async def test_marks_viewer_favorites(client: AsyncClient, session: AsyncSession) -> None:
    category = await make_category(session)
    source = await make_listing(session, category=category)
    liked = await make_listing(session, category=category)
    viewer = await make_user(session)
    session.add(Favorite(user_id=viewer.id, listing_id=liked.id))
    await session.commit()
    token = await make_token(session, viewer)

    response = await client.get(f"/api/listings/{source.id}/similar", headers={"Authorization": f"Bearer {token}"})

    assert response.json()["data"][0]["is_favorite"] is True


async def test_hidden_or_invalid_source_is_not_found(client: AsyncClient, session: AsyncSession) -> None:
    draft = await make_listing(session, **DRAFT)

    for listing_id in (str(draft.id), "abc", "99999999999999999999"):
        assert (await client.get(f"/api/listings/{listing_id}/similar")).status_code == 404


async def test_author_sees_similar_for_own_draft(client: AsyncClient, session: AsyncSession) -> None:
    author = await make_user(session)
    category = await make_category(session)
    draft = await make_listing(session, author=author, category=category, **DRAFT)
    neighbour = await make_listing(session, category=category)
    token = await make_token(session, author)

    assert await similar_ids(client, draft, {"Authorization": f"Bearer {token}"}) == [neighbour.id]
