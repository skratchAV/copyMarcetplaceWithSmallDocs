"""Создание тестовых записей. Каждая функция фиксирует транзакцию, чтобы запись увидел и API."""

from datetime import UTC, datetime, timedelta
from typing import Any

from faker import Faker
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import hash_password, issue_token
from app.enums import Currency, ListingAttributeType, ListingStatus, OfferType, PriceType
from app.models import (
    Category,
    Conversation,
    Listing,
    ListingAttribute,
    ListingAttributeOption,
    ListingImage,
    Location,
    Message,
    User,
)

TEST_PASSWORD = "password"
_TEST_PASSWORD_HASH = hash_password(TEST_PASSWORD)

faker = Faker()

DRAFT = {"status": ListingStatus.DRAFT, "published_at": None, "expires_at": None, "views_count": 0}
FREE = {"offer_type": OfferType.GIVE_AWAY, "price": None, "currency": None, "price_type": PriceType.FREE}


async def _saved[Record](session: AsyncSession, record: Record) -> Record:
    session.add(record)
    await session.commit()
    return record


async def make_user(session: AsyncSession, **overrides: Any) -> User:
    return await _saved(session, User(**{
        "name": faker.name(),
        "email": faker.unique.safe_email(),
        "phone": "+373" + faker.unique.numerify("6#######"),
        "password_hash": _TEST_PASSWORD_HASH,
        **overrides,
    }))


async def make_token(session: AsyncSession, user: User) -> str:
    token = await issue_token(session, user, "tests")
    await session.commit()
    return token


async def make_location(session: AsyncSession, **overrides: Any) -> Location:
    name = faker.unique.city()
    return await _saved(session, Location(**{"slug": faker.unique.slug(), "name_ro": name, "name_ru": name, **overrides}))


async def make_category(session: AsyncSession, **overrides: Any) -> Category:
    name = faker.unique.word()
    return await _saved(session, Category(**{"slug": faker.unique.slug(), "name_ro": name, "name_ru": name, **overrides}))


async def make_attribute(session: AsyncSession, **overrides: Any) -> ListingAttribute:
    name = faker.unique.word()
    return await _saved(session, ListingAttribute(**{
        "slug": faker.unique.slug(),
        "name_ro": name,
        "name_ru": name,
        "type": ListingAttributeType.NUMBER,
        **overrides,
    }))


async def make_listing(
    session: AsyncSession,
    author: User | None = None,
    category: Category | None = None,
    location: Location | None = None,
    **overrides: Any,
) -> Listing:
    now = datetime.now(UTC)
    author = author or await make_user(session)
    category = category or await make_category(session)
    location = location or await make_location(session)
    return await _saved(session, Listing(**{
        "user_id": author.id,
        "category_id": category.id,
        "location_id": location.id,
        "offer_type": OfferType.SELL,
        "title": faker.sentence(nb_words=4).rstrip("."),
        "description": faker.paragraph(),
        "price": faker.random_int(100, 500_000),
        "currency": faker.random_element(list(Currency)),
        "price_type": PriceType.FIXED,
        "status": ListingStatus.ACTIVE,
        "published_at": now,
        "expires_at": now + timedelta(days=Listing.PUBLICATION_DAYS),
        "views_count": faker.random_int(0, 1000),
        **overrides,
    }))


async def make_image(session: AsyncSession, listing: Listing, **overrides: Any) -> ListingImage:
    return await _saved(session, ListingImage(**{
        "listing_id": listing.id,
        "path": f"listings/{faker.uuid4()}.jpg",
        **overrides,
    }))


async def make_conversation(session: AsyncSession) -> Conversation:
    listing = await make_listing(session)
    buyer = await make_user(session)
    return await _saved(session, Conversation(listing_id=listing.id, buyer_id=buyer.id, seller_id=listing.user_id))


async def make_message(session: AsyncSession, conversation: Conversation, **overrides: Any) -> Message:
    return await _saved(session, Message(**{
        "conversation_id": conversation.id,
        "sender_id": conversation.buyer_id,
        "body": faker.sentence(),
        **overrides,
    }))


async def by_slug[Record: (Category, Location, ListingAttribute)](
    session: AsyncSession, model: type[Record], slug: str
) -> Record:
    return await session.scalar(select(model).where(model.slug == slug))


async def option_of(session: AsyncSession, attribute_slug: str, value_ro: str) -> ListingAttributeOption:
    attribute = await by_slug(session, ListingAttribute, attribute_slug)
    return await session.scalar(
        select(ListingAttributeOption).where(
            ListingAttributeOption.listing_attribute_id == attribute.id, ListingAttributeOption.value_ro == value_ro
        )
    )
