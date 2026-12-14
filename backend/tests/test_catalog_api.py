from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Currency, ListingStatus
from app.models import Category, Listing, ListingAttribute, ListingAttributeOption, ListingAttributeValue, Location
from tests.factories import FREE, by_slug, make_image, make_listing, option_of

pytestmark = pytest.mark.usefixtures("reference_data")


async def listing_in(
    session: AsyncSession, category_slug: str, location_slug: str = "chisinau-centru", **overrides: Any
) -> Listing:
    return await make_listing(
        session,
        category=await by_slug(session, Category, category_slug),
        location=await by_slug(session, Location, location_slug),
        **overrides,
    )


async def car(session: AsyncSession, brand: ListingAttributeOption, year: int) -> Listing:
    listing = await listing_in(session, "cars")
    year_attribute = await by_slug(session, ListingAttribute, "manufacture-year")
    session.add_all([
        ListingAttributeValue(
            listing_id=listing.id,
            listing_attribute_id=brand.listing_attribute_id,
            listing_attribute_option_id=brand.id,
        ),
        ListingAttributeValue(listing_id=listing.id, listing_attribute_id=year_attribute.id, value_number=Decimal(year)),
    ])
    await session.commit()
    return listing


async def catalog_ids(client: AsyncClient, query: str = "") -> list[int]:
    response = await client.get(f"/api/listings?{query}")
    assert response.status_code == 200, response.text
    return [listing["id"] for listing in response.json()["data"]]


async def test_catalog_shows_only_active_unexpired_listings(client: AsyncClient, session: AsyncSession) -> None:
    visible = await listing_in(session, "cars")
    await listing_in(session, "cars", status=ListingStatus.DRAFT)
    await listing_in(session, "cars", expires_at=datetime.now(UTC) - timedelta(days=1))
    await listing_in(session, "cars", deleted_at=datetime.now(UTC))

    assert await catalog_ids(client) == [visible.id]


async def test_parent_category_and_city_include_their_descendants(client: AsyncClient, session: AsyncSession) -> None:
    car_listing = await listing_in(session, "cars", "chisinau-botanica")
    motorcycle = await listing_in(session, "motorcycles", "chisinau")
    await listing_in(session, "phones", "balti")

    assert sorted(await catalog_ids(client, "category=transport")) == sorted([car_listing.id, motorcycle.id])
    assert sorted(await catalog_ids(client, "location=chisinau")) == sorted([car_listing.id, motorcycle.id])


async def test_unknown_category_is_a_validation_error(client: AsyncClient) -> None:
    response = await client.get("/api/listings?category=no-such-category")

    assert response.status_code == 422
    assert "category" in response.json()["errors"]


async def test_filters_by_select_option_and_number_range(client: AsyncClient, session: AsyncSession) -> None:
    toyota = await option_of(session, "car-brand", "Toyota")
    bmw = await option_of(session, "car-brand", "BMW")
    new_toyota = await car(session, toyota, 2020)
    await car(session, toyota, 2005)
    await car(session, bmw, 2021)

    ids = await catalog_ids(client, f"category=cars&filters[car-brand]={toyota.id}&filters[manufacture-year][min]=2015")

    assert ids == [new_toyota.id]


async def test_select_filter_accepts_several_options(client: AsyncClient, session: AsyncSession) -> None:
    toyota = await option_of(session, "car-brand", "Toyota")
    bmw = await option_of(session, "car-brand", "BMW")
    dacia = await option_of(session, "car-brand", "Dacia")
    toyota_car = await car(session, toyota, 2020)
    bmw_car = await car(session, bmw, 2020)
    await car(session, dacia, 2020)

    ids = await catalog_ids(client, f"category=cars&filters[car-brand]={toyota.id},{bmw.id}")

    assert sorted(ids) == sorted([toyota_car.id, bmw_car.id])


async def test_filters_outside_category_are_ignored(client: AsyncClient, session: AsyncSession) -> None:
    listing = await listing_in(session, "cars")

    assert await catalog_ids(client, "category=cars&filters[rooms]=999&filters[unknown]=1") == [listing.id]


async def test_empty_parameters_are_ignored(client: AsyncClient, session: AsyncSession) -> None:
    listing = await listing_in(session, "cars")

    assert await catalog_ids(client, "q=&category=&offer_type=&sort=&per_page=") == [listing.id]


async def test_price_range_applies_within_chosen_currency(client: AsyncClient, session: AsyncSession) -> None:
    cheap_in_mdl = await listing_in(session, "cars", price=5_000, currency=Currency.MDL)
    await listing_in(session, "cars", price=50_000, currency=Currency.MDL)
    await listing_in(session, "cars", price=5_000, currency=Currency.EUR)

    assert await catalog_ids(client, "currency=MDL&price_max=10000") == [cheap_in_mdl.id]
    response = await client.get("/api/listings?price_max=10000")
    assert response.status_code == 422
    assert "currency" in response.json()["errors"]


async def test_text_search_matches_title_regardless_of_case(client: AsyncClient, session: AsyncSession) -> None:
    match = await listing_in(session, "cars", title="Toyota Camry 2018")
    await listing_in(session, "cars", title="BMW X5")

    assert await catalog_ids(client, "q=camry") == [match.id]


async def test_text_search_treats_wildcards_literally(client: AsyncClient, session: AsyncSession) -> None:
    await listing_in(session, "cars", title="BMW X5")

    assert await catalog_ids(client, "q=%25") == []


async def test_price_sort_compares_prices_within_one_currency(client: AsyncClient, session: AsyncSession) -> None:
    expensive = await listing_in(session, "cars", price=900, currency=Currency.MDL)
    cheap = await listing_in(session, "cars", price=100, currency=Currency.MDL)
    await listing_in(session, "cars", price=500, currency=Currency.EUR)
    await listing_in(session, "cars", **FREE)

    assert await catalog_ids(client, "sort=price_asc&currency=MDL") == [cheap.id, expensive.id]
    assert await catalog_ids(client, "sort=price_desc&currency=MDL") == [expensive.id, cheap.id]
    response = await client.get("/api/listings?sort=price_asc")
    assert response.status_code == 422
    assert "currency" in response.json()["errors"]


async def test_search_with_malformed_utf8_is_rejected_instead_of_failing(client: AsyncClient) -> None:
    assert (await client.get("/api/listings?q=%EA%E8")).status_code == 400


async def test_cover_is_image_with_lowest_position(client: AsyncClient, session: AsyncSession) -> None:
    listing = await listing_in(session, "cars")
    await make_image(session, listing, position=2, path="listings/third.jpg")
    await make_image(session, listing, position=0, path="listings/cover.jpg")
    await make_image(session, listing, position=1, path="listings/second.jpg")

    response = await client.get("/api/listings")

    assert response.json()["data"][0]["cover_url"].endswith("listings/cover.jpg")


async def test_catalog_is_paginated(client: AsyncClient, session: AsyncSession) -> None:
    for _ in range(3):
        await listing_in(session, "cars")

    response = await client.get("/api/listings?per_page=2")

    assert len(response.json()["data"]) == 2
    assert response.json()["meta"]["total"] == 3
    assert response.json()["meta"]["last_page"] == 2
    assert response.json()["links"]["next"].endswith("page=2")
