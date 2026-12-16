"""Демо-наполнение для разработки: пользователи и объявления со значениями всех характеристик рубрики."""

import random
from datetime import UTC, date, datetime, timedelta

from faker import Faker
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.auth import hash_password
from app.enums import Currency, ListingAttributeType, ListingStatus, OfferType, PriceType
from app.models import (
    Category,
    CategoryListingAttribute,
    Listing,
    ListingAttribute,
    ListingAttributeValue,
    ListingImage,
    Location,
    User,
)

LISTINGS_COUNT = 30
AUTHORS_COUNT = 5
LAPTOPS_SLUG = "laptops"
LAPTOPS_PER_BRAND = 3
LAPTOP_PRICE_RANGES_MDL = {
    "Acer": (6000, 14000),
    "Asus": (6000, 14000),
    "HP": (6000, 14000),
    "Lenovo": (6000, 14000),
    "Dell": (8000, 18000),
    "Apple": (18000, 40000),
}
LAPTOP_MODELS = ["Pro", "Air", "Slim", "Book", "Gaming", "Ultra"]
DEMO_PASSWORD = "password"
TEST_USER_EMAIL = "test@example.com"

faker = Faker()


async def seed_demo_listings(session: AsyncSession) -> None:
    password_hash = hash_password(DEMO_PASSWORD)
    if not await session.scalar(select(exists().where(User.email == TEST_USER_EMAIL))):
        session.add(demo_user(password_hash, name="Test User", email=TEST_USER_EMAIL))
    authors = [demo_user(password_hash) for _ in range(AUTHORS_COUNT)]
    session.add_all(authors)
    await session.flush()

    leaf_categories = list(await session.scalars(_leaf_categories_with_attributes()))
    locations = list(await session.scalars(select(Location)))
    for _ in range(LISTINGS_COUNT):
        category = random.choice(leaf_categories)
        listing = demo_listing(author=random.choice(authors), category=category, location=random.choice(locations))
        session.add(listing)
        await session.flush()
        session.add_all(
            ListingImage(listing_id=listing.id, path=f"listings/{faker.uuid4()}.jpg", position=position)
            for position in range(random.randint(1, 4))
        )
        session.add_all(
            ListingAttributeValue(
                listing_id=listing.id,
                listing_attribute_id=link.attribute.id,
                **{link.attribute.type.value_column: fake_attribute_value(link.attribute)},
            )
            for link in category.attribute_links
        )
    await session.flush()
    await seed_demo_laptops(session)


async def seed_demo_laptops(session: AsyncSession) -> None:
    laptops = await session.scalar(select(Category).where(Category.slug == LAPTOPS_SLUG))
    brand = await session.scalar(
        select(ListingAttribute)
        .where(ListingAttribute.slug == "laptop-brand")
        .options(selectinload(ListingAttribute.options))
    )
    already_seeded = await session.scalar(
        select(exists().where(ListingAttributeValue.listing_attribute_id == brand.id))
    )
    if already_seeded:
        return

    authors = list(await session.scalars(select(User).limit(AUTHORS_COUNT)))
    locations = list(await session.scalars(select(Location)))
    for option in brand.options:
        low, high = LAPTOP_PRICE_RANGES_MDL[option.value_ro]
        for _ in range(LAPTOPS_PER_BRAND):
            listing = demo_listing(author=random.choice(authors), category=laptops, location=random.choice(locations))
            listing.title = f"{option.value_ro} {random.choice(LAPTOP_MODELS)} {random.randint(13, 17)}"
            listing.price = random.randint(low, high)
            listing.currency = Currency.MDL
            session.add(listing)
            await session.flush()
            session.add_all(
                ListingImage(listing_id=listing.id, path=f"listings/{faker.uuid4()}.jpg", position=position)
                for position in range(random.randint(1, 2))
            )
            session.add(ListingAttributeValue(
                listing_id=listing.id, listing_attribute_id=brand.id, listing_attribute_option_id=option.id
            ))
    await session.flush()


def demo_user(password_hash: str, name: str | None = None, email: str | None = None) -> User:
    now = datetime.now(UTC)
    return User(
        name=name or faker.name(),
        email=email or faker.unique.safe_email(),
        email_verified_at=now,
        phone="+373" + faker.unique.numerify("6#######"),
        phone_verified_at=now,
        password_hash=password_hash,
    )


def demo_listing(author: User, category: Category, location: Location) -> Listing:
    now = datetime.now(UTC)
    return Listing(
        user_id=author.id,
        category_id=category.id,
        location_id=location.id,
        offer_type=OfferType.SELL,
        title=faker.sentence(nb_words=4).rstrip("."),
        description="\n\n".join(faker.paragraphs(nb=2)),
        price=random.randint(100, 500_000),
        currency=random.choice(list(Currency)),
        price_type=PriceType.FIXED,
        status=ListingStatus.ACTIVE,
        published_at=now,
        expires_at=now + timedelta(days=Listing.PUBLICATION_DAYS),
        views_count=random.randint(0, 1000),
    )


def fake_attribute_value(attribute: ListingAttribute) -> int | str | bool:
    match attribute.type:
        case ListingAttributeType.SELECT:
            return random.choice(attribute.options).id
        case ListingAttributeType.BOOLEAN:
            return faker.boolean()
        case ListingAttributeType.TEXT:
            return faker.word()
        case ListingAttributeType.NUMBER:
            match attribute.slug:
                case "manufacture-year":
                    return random.randint(2000, date.today().year)
                case "mileage":
                    return random.randint(0, 300_000)
                case "total-area":
                    return random.randint(25, 250)
                case _:
                    return random.randint(1, 100)


def _leaf_categories_with_attributes():
    child = aliased(Category)
    return (
        select(Category)
        .where(~exists().where(child.parent_id == Category.id), Category.slug != LAPTOPS_SLUG)
        .options(
            selectinload(Category.attribute_links)
            .selectinload(CategoryListingAttribute.attribute)
            .selectinload(ListingAttribute.options)
        )
    )
