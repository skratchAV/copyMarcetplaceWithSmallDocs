from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.catalog.hierarchy import category_accepts_listings
from app.enums import Currency
from app.models import (
    Category,
    CategoryListingAttribute,
    Listing,
    ListingAttribute,
    ListingAttributeOption,
    ListingAttributeValue,
    Location,
)
from app.seed.demo_listings import LAPTOP_PRICE_RANGES_MDL, seed_demo_listings
from app.seed.reference_data import seed_reference_data


async def test_seeding_fills_catalog_with_listings_in_leaf_categories(session: AsyncSession) -> None:
    await seed_reference_data(session)
    await seed_demo_listings(session)
    await session.commit()

    botanica = await session.scalar(select(Location).where(Location.slug == "chisinau-botanica"))
    chisinau = await session.get(Location, botanica.parent_id)
    assert chisinau.slug == "chisinau"

    listings = (await session.scalars(
        select(Listing).options(
            selectinload(Listing.category).selectinload(Category.attribute_links),
            selectinload(Listing.attribute_values),
            selectinload(Listing.images),
        )
    )).all()
    assert listings
    for listing in listings:
        assert await category_accepts_listings(session, listing.category)
        assert len(listing.attribute_values) == len(listing.category.attribute_links)
        assert listing.images


async def test_reference_data_can_be_seeded_repeatedly(session: AsyncSession) -> None:
    await seed_reference_data(session)
    await session.commit()
    counts = [
        await session.scalar(select(func.count()).select_from(model))
        for model in (Category, Location, CategoryListingAttribute)
    ]

    await seed_reference_data(session)
    await session.commit()

    assert counts == [
        await session.scalar(select(func.count()).select_from(model))
        for model in (Category, Location, CategoryListingAttribute)
    ]


async def test_brand_attributes_are_flagged(session: AsyncSession) -> None:
    await seed_reference_data(session)
    await session.commit()

    attributes = {
        attribute.slug: attribute
        for attribute in await session.scalars(
            select(ListingAttribute).options(selectinload(ListingAttribute.options))
        )
    }
    for slug in ("car-brand", "phone-brand", "laptop-brand"):
        assert attributes[slug].is_brand is True
    assert attributes["mileage"].is_brand is False
    assert len(attributes["laptop-brand"].options) == 6

    link = await session.scalar(
        select(CategoryListingAttribute)
        .join(Category, Category.id == CategoryListingAttribute.category_id)
        .where(Category.slug == "laptops", CategoryListingAttribute.listing_attribute_id == attributes["laptop-brand"].id)
    )
    assert link.is_required is True
    assert link.is_filterable is True


async def test_demo_laptops_have_brand_prices_and_seed_is_repeatable(session: AsyncSession) -> None:
    for _ in range(2):
        await seed_reference_data(session)
        await seed_demo_listings(session)
        await session.commit()

    laptops = (await session.scalars(
        select(Listing)
        .join(Category, Category.id == Listing.category_id)
        .where(Category.slug == "laptops")
        .options(selectinload(Listing.attribute_values).selectinload(ListingAttributeValue.option))
    )).all()
    assert len(laptops) == 18
    for laptop in laptops:
        [brand_value] = laptop.attribute_values
        brand = brand_value.option.value_ro
        assert laptop.title.startswith(f"{brand} ")
        assert laptop.currency is Currency.MDL
        low, high = LAPTOP_PRICE_RANGES_MDL[brand]
        assert low <= laptop.price <= high
        assert (laptop.price >= 18000 if brand == "Apple" else laptop.price <= 18000)

    brand_options = await session.scalar(
        select(func.count()).select_from(ListingAttributeOption)
        .join(ListingAttribute).where(ListingAttribute.slug == "laptop-brand")
    )
    assert brand_options == 6
