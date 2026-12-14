import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category

pytestmark = pytest.mark.usefixtures("reference_data")


async def deactivate(session: AsyncSession, slug: str) -> None:
    await session.execute(update(Category).where(Category.slug == slug).values(is_active=False))
    await session.commit()


async def test_categories_are_returned_as_tree_without_inactive_ones(client: AsyncClient, session: AsyncSession) -> None:
    await deactivate(session, "laptops")

    roots = (await client.get("/api/categories")).json()["data"]

    assert [root["slug"] for root in roots] == ["transport", "real-estate", "electronics"]
    electronics = next(root for root in roots if root["slug"] == "electronics")
    assert [child["slug"] for child in electronics["children"]] == ["phones"]


async def test_category_page_lists_breadcrumbs_and_attributes_for_form_and_filters(client: AsyncClient) -> None:
    response = await client.get("/api/categories/cars")

    assert response.status_code == 200
    category = response.json()["data"]
    assert category["accepts_listings"] is True
    assert [crumb["slug"] for crumb in category["breadcrumbs"]] == ["transport", "cars"]
    brand, _, mileage = category["listing_attributes"]
    assert brand["slug"] == "car-brand"
    assert brand["type"] == "select"
    assert brand["is_required"] is True
    assert brand["options"][0]["label"] == "Toyota"
    assert mileage["unit"] == "km"


async def test_parent_category_does_not_accept_listings(client: AsyncClient) -> None:
    category = (await client.get("/api/categories/transport")).json()["data"]

    assert category["accepts_listings"] is False
    assert [child["slug"] for child in category["children"]] == ["cars", "motorcycles"]


async def test_names_follow_accept_language_with_romanian_by_default(client: AsyncClient) -> None:
    default = await client.get("/api/categories/cars")
    russian = await client.get("/api/categories/cars", headers={"Accept-Language": "ru-RU,ru;q=0.9"})

    assert default.json()["data"]["name"] == "Autoturisme"
    assert russian.json()["data"]["name"] == "Легковые автомобили"


async def test_inactive_category_page_is_not_found(client: AsyncClient, session: AsyncSession) -> None:
    await deactivate(session, "cars")

    assert (await client.get("/api/categories/cars")).status_code == 404


async def test_locations_are_returned_as_tree(client: AsyncClient) -> None:
    locations = (await client.get("/api/locations")).json()["data"]

    chisinau = next(location for location in locations if location["slug"] == "chisinau")
    assert "chisinau-botanica" in [district["slug"] for district in chisinau["children"]]
