from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Currency, ListingAttributeType, OfferType
from app.models import (
    Category,
    CategoryListingAttribute,
    Listing,
    ListingAttribute,
    ListingAttributeOption,
    ListingAttributeValue,
)
from tests.factories import make_attribute, make_category, make_listing, make_token, make_user

START = datetime.now(UTC) - timedelta(days=1)


@dataclass
class Laptops:
    category: Category
    brand: ListingAttribute
    options: dict[str, ListingAttributeOption]
    headers: dict[str, str]
    published: int = 0

    async def listing(self, session: AsyncSession, brand: str | None, price: int | None, **overrides: Any) -> Listing:
        """Каждое следующее объявление публикуется позже предыдущего."""
        self.published += 1
        listing = await make_listing(session, category=self.category, **{
            "offer_type": OfferType.SELL,
            "price": price,
            "currency": Currency.MDL,
            "published_at": START + timedelta(minutes=self.published),
            **overrides,
        })
        if brand is not None:
            session.add(ListingAttributeValue(
                listing_id=listing.id,
                listing_attribute_id=self.brand.id,
                listing_attribute_option_id=self.options[brand].id,
            ))
            await session.commit()
        return listing


async def laptops(session: AsyncSession) -> Laptops:
    category = await make_category(session)
    brand = await make_attribute(session, type=ListingAttributeType.SELECT, is_brand=True)
    options = {name: ListingAttributeOption(listing_attribute_id=brand.id, value_ro=name, value_ru=name)
               for name in ("Acer", "Dell", "Apple")}
    session.add_all([
        *options.values(),
        CategoryListingAttribute(category_id=category.id, listing_attribute_id=brand.id, is_filterable=True),
    ])
    await session.commit()
    token = await make_token(session, await make_user(session))
    return Laptops(category, brand, options, {"Authorization": f"Bearer {token}"})


@dataclass
class Offers:
    acer_11k: Listing
    dell_11k: Listing
    dell_16k: Listing
    apple_25k: Listing


async def offers(session: AsyncSession, shop: Laptops) -> Offers:
    return Offers(
        acer_11k=await shop.listing(session, "Acer", 11_000),
        dell_11k=await shop.listing(session, "Dell", 11_000),
        dell_16k=await shop.listing(session, "Dell", 16_000),
        apple_25k=await shop.listing(session, "Apple", 25_000),
    )


async def favorite(client: AsyncClient, shop: Laptops, listing: Listing) -> None:
    assert (await client.put(f"/api/favorites/{listing.id}", headers=shop.headers)).status_code == 204


async def acer_favorite(session: AsyncSession, client: AsyncClient, shop: Laptops) -> Listing:
    listing = await shop.listing(session, "Acer", 10_000)
    await favorite(client, shop, listing)
    return listing


async def catalog_ids(client: AsyncClient, query: str, headers: dict[str, str] | None = None) -> list[int]:
    response = await client.get(f"/api/listings?{query}", headers=headers or {})
    assert response.status_code == 200, response.text
    return [listing["id"] for listing in response.json()["data"]]


async def test_favorites_reorder_catalog_by_price_and_brand(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids.index(listed.acer_11k.id) < ids.index(listed.dell_11k.id) < ids.index(listed.dell_16k.id)
    assert ids[-1] == listed.apple_25k.id


async def test_eur_price_is_compared_in_mdl(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    in_euro = await shop.listing(session, None, 600, currency=Currency.EUR)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids.index(listed.acer_11k.id) < ids.index(in_euro.id) < ids.index(listed.dell_16k.id)


async def test_listing_without_price_gets_no_brand_bonus(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    unpriced_acer = await shop.listing(session, "Acer", None, currency=None, published_at=START)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids[-2:] == [listed.apple_25k.id, unpriced_acer.id]


async def test_explicit_newest_sort_ignores_favorites(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}&sort=newest", shop.headers)

    assert ids[0] == listed.apple_25k.id


async def test_guest_gets_newest_order(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}")

    assert ids[0] == listed.apple_25k.id


def newest_first(listed: Offers) -> list[int]:
    return [listed.apple_25k.id, listed.dell_16k.id, listed.dell_11k.id, listed.acer_11k.id]


async def test_buy_favorite_does_not_shape_sell_results(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    wanted = await shop.listing(session, "Acer", 10_000, offer_type=OfferType.BUY)
    await favorite(client, shop, wanted)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}&offer_type=sell", shop.headers)

    assert ids == newest_first(listed)


async def test_deleted_favorite_listing_is_not_in_profile(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    liked.deleted_at = datetime.now(UTC)
    await session.commit()

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids == newest_first(listed)


async def test_other_users_favorites_are_ignored(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    other_viewer = {"Authorization": f"Bearer {await make_token(session, await make_user(session))}"}

    ids = await catalog_ids(client, f"category={shop.category.slug}", other_viewer)

    assert ids == [*newest_first(listed), liked.id]


async def test_favorite_in_other_category_is_ignored(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    elsewhere = await shop.listing(session, "Acer", 10_000, category_id=(await make_category(session)).id)
    await favorite(client, shop, elsewhere)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids == newest_first(listed)


async def test_unpriced_favorite_gives_brand_bonus_only(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await shop.listing(session, "Acer", None, currency=None)
    await favorite(client, shop, liked)
    listed = await offers(session, shop)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids == [listed.acer_11k.id, listed.apple_25k.id, listed.dell_16k.id, listed.dell_11k.id, liked.id]


async def test_usd_price_is_compared_in_mdl(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    # 650 USD = 11 570 MDL (inside the range); at the EUR rate it would fall outside.
    in_dollars = await shop.listing(session, None, 650, currency=Currency.USD)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids.index(listed.acer_11k.id) < ids.index(in_dollars.id) < ids.index(listed.dell_11k.id)


async def test_closeness_at_range_boundaries(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await shop.listing(session, None, 12_000)
    await favorite(client, shop, liked)
    at_lower_bound = await shop.listing(session, None, 10_000)
    at_upper_bound = await shop.listing(session, None, 14_400)
    inside = await shop.listing(session, None, 12_000)
    a_bit_above = await shop.listing(session, None, 20_000)
    half_lower_bound = await shop.listing(session, None, 5_000)
    twice_upper_bound = await shop.listing(session, None, 28_800)
    unpriced = await shop.listing(session, None, None, currency=None)

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids == [
        inside.id, at_upper_bound.id, at_lower_bound.id, liked.id,
        a_bit_above.id,
        unpriced.id, twice_upper_bound.id, half_lower_bound.id,
    ]


async def test_removed_favorite_stops_affecting_order(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    assert (await client.delete(f"/api/favorites/{liked.id}", headers=shop.headers)).status_code == 204

    ids = await catalog_ids(client, f"category={shop.category.slug}", shop.headers)

    assert ids == [listed.apple_25k.id, listed.dell_16k.id, listed.dell_11k.id, listed.acer_11k.id, liked.id]


async def test_personalized_pages_do_not_overlap(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    liked = await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    same_moment = listed.dell_11k.published_at
    twins = [await shop.listing(session, "Dell", 11_000, published_at=same_moment) for _ in range(2)]
    all_ids = {liked.id, *(item.id for item in vars(listed).values()), *(twin.id for twin in twins)}

    pages = [
        await catalog_ids(client, f"category={shop.category.slug}&per_page=3&page={page}", shop.headers)
        for page in (1, 2, 3)
    ]

    seen = [listing_id for page in pages for listing_id in page]
    assert len(seen) == len(set(seen)) == 7
    assert set(seen) == all_ids


async def test_filters_still_apply_with_personalization(client: AsyncClient, session: AsyncSession) -> None:
    shop = await laptops(session)
    await acer_favorite(session, client, shop)
    listed = await offers(session, shop)
    dell = shop.options["Dell"]

    ids = await catalog_ids(
        client, f"category={shop.category.slug}&filters[{shop.brand.slug}]={dell.id}", shop.headers
    )

    assert ids == [listed.dell_11k.id, listed.dell_16k.id]
