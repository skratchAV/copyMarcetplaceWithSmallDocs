from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.enums import ListingStatus
from app.models import Category, Listing, ListingAttributeValue, Location, User
from tests.factories import by_slug, make_token, make_user, option_of

pytestmark = pytest.mark.usefixtures("reference_data")


@pytest.fixture
async def author(session: AsyncSession) -> User:
    return await make_user(session)


@pytest.fixture
async def author_headers(session: AsyncSession, author: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {await make_token(session, author)}"}


@pytest.fixture
async def car_payload(session: AsyncSession) -> dict[str, Any]:
    return {
        "category_id": (await by_slug(session, Category, "cars")).id,
        "location_id": (await by_slug(session, Location, "chisinau-botanica")).id,
        "offer_type": "sell",
        "title": "Toyota Corolla 2018",
        "description": "Один владелец, сервисная книжка.",
        "price_type": "negotiable",
        "price": 7500,
        "currency": "EUR",
        "attribute_values": {
            "car-brand": (await option_of(session, "car-brand", "Toyota")).id,
            "manufacture-year": 2018,
            "mileage": 98000,
        },
    }


async def publish(client: AsyncClient, headers: dict[str, str], payload: dict[str, Any]):
    return await client.post("/api/listings", json=payload, headers=headers)


async def stored_listing(session: AsyncSession, listing_id: int) -> Listing:
    return await session.scalar(
        select(Listing)
        .where(Listing.id == listing_id)
        .options(selectinload(Listing.attribute_values).selectinload(ListingAttributeValue.listing_attribute))
    )


async def test_guest_cannot_publish(client: AsyncClient, car_payload: dict[str, Any]) -> None:
    assert (await publish(client, {}, car_payload)).status_code == 401


async def test_author_publishes_car_with_attribute_values(
    client: AsyncClient, session: AsyncSession, author: User, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    response = await publish(client, author_headers, car_payload)

    assert response.status_code == 201
    card = response.json()["data"]
    assert card["status"] == "active"
    assert card["views_count"] == 0
    assert card["price"] == {"amount": 7500, "currency": "EUR", "type": "negotiable"}
    assert card["author"]["id"] == author.id
    listing = await stored_listing(session, card["id"])
    values = {value.listing_attribute.slug: value for value in listing.attribute_values}
    assert listing.status == ListingStatus.ACTIVE
    assert listing.expires_at > datetime.now(UTC)
    assert values["car-brand"].listing_attribute_option_id == (await option_of(session, "car-brand", "Toyota")).id
    assert values["manufacture-year"].value_number == 2018


async def test_status_and_author_from_request_are_ignored(
    client: AsyncClient, session: AsyncSession, author: User, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    other_user = await make_user(session)

    response = await publish(client, author_headers, {**car_payload, "status": "draft", "user_id": other_user.id})

    assert response.status_code == 201
    listing = await stored_listing(session, response.json()["data"]["id"])
    assert listing.status == ListingStatus.ACTIVE
    assert listing.user_id == author.id


async def test_listing_cannot_be_placed_in_parent_category(
    client: AsyncClient, session: AsyncSession, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    transport = await by_slug(session, Category, "transport")

    response = await publish(client, author_headers, {**car_payload, "category_id": transport.id, "attribute_values": []})

    assert response.status_code == 422
    assert "category_id" in response.json()["errors"]


async def test_required_attributes_must_be_filled(
    client: AsyncClient, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    response = await publish(client, author_headers, {**car_payload, "attribute_values": {"mileage": 1000}})

    assert response.status_code == 422
    assert {"attribute_values.car-brand", "attribute_values.manufacture-year"} <= response.json()["errors"].keys()


async def test_select_accepts_only_options_of_its_attribute(
    client: AsyncClient, session: AsyncSession, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    car_payload["attribute_values"]["car-brand"] = (await option_of(session, "phone-brand", "Apple")).id

    response = await publish(client, author_headers, car_payload)

    assert response.status_code == 422
    assert "attribute_values.car-brand" in response.json()["errors"]


async def test_attributes_of_other_categories_are_rejected(
    client: AsyncClient, session: AsyncSession, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    car_payload["attribute_values"]["rooms"] = (await option_of(session, "rooms", "2")).id

    response = await publish(client, author_headers, car_payload)

    assert response.status_code == 422
    assert "attribute_values.rooms" in response.json()["errors"]


async def test_number_attribute_must_fit_database_column(
    client: AsyncClient, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    car_payload["attribute_values"]["mileage"] = 1e15

    response = await publish(client, author_headers, car_payload)

    assert response.status_code == 422
    assert "attribute_values.mileage" in response.json()["errors"]


async def test_free_listing_needs_no_price(
    client: AsyncClient, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    payload = {**car_payload, "offer_type": "give_away", "price_type": "free"}
    del payload["price"], payload["currency"]

    response = await publish(client, author_headers, payload)

    assert response.status_code == 201
    assert response.json()["data"]["price"] == {"amount": None, "currency": None, "type": "free"}


async def test_priced_listing_needs_price_and_currency(
    client: AsyncClient, author_headers: dict[str, str], car_payload: dict[str, Any]
) -> None:
    del car_payload["price"], car_payload["currency"]

    response = await publish(client, author_headers, car_payload)

    assert response.status_code == 422
    assert {"price", "currency"} <= response.json()["errors"].keys()
