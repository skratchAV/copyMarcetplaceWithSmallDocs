from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.catalog.hierarchy import category_accepts_listings
from app.models import Category, CategoryListingAttribute, Listing, Location
from app.seed.demo_listings import seed_demo_listings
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
