"""Правила, которые держит сама база: уникальность, запрет удаления, значения по умолчанию."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.catalog.hierarchy import category_accepts_listings
from app.enums import UserRole
from app.models import Category, CategoryListingAttribute, Conversation, Favorite, User
from tests.factories import make_attribute, make_category, make_conversation, make_listing, make_message, make_user


async def test_new_user_is_regular_user_with_romanian_locale(session: AsyncSession) -> None:
    user = await make_user(session)
    await session.refresh(user)

    assert user.role == UserRole.USER
    assert user.locale == "ro"


async def test_only_active_leaf_category_accepts_listings(session: AsyncSession) -> None:
    parent = await make_category(session)
    leaf = await make_category(session, parent_id=parent.id)
    inactive_leaf = await make_category(session, parent_id=parent.id, is_active=False)

    assert not await category_accepts_listings(session, parent)
    assert await category_accepts_listings(session, leaf)
    assert not await category_accepts_listings(session, inactive_leaf)


async def test_listing_attributes_carry_category_specific_settings_in_order(session: AsyncSession) -> None:
    category = await make_category(session)
    mileage = await make_attribute(session, slug="mileage")
    brand = await make_attribute(session, slug="brand")
    session.add_all([
        CategoryListingAttribute(category_id=category.id, listing_attribute_id=mileage.id, position=1),
        CategoryListingAttribute(category_id=category.id, listing_attribute_id=brand.id, position=0, is_required=True),
    ])
    await session.commit()

    reloaded = await session.scalar(
        select(Category)
        .where(Category.id == category.id)
        .options(selectinload(Category.attribute_links).selectinload(CategoryListingAttribute.attribute))
        .execution_options(populate_existing=True)
    )

    assert [link.attribute.slug for link in reloaded.attribute_links] == ["brand", "mileage"]
    assert [link.is_required for link in reloaded.attribute_links] == [True, False]


async def test_category_with_listings_cannot_be_deleted(session: AsyncSession) -> None:
    category = await make_category(session)
    await make_listing(session, category=category)

    with pytest.raises(IntegrityError):
        await session.execute(delete(Category).where(Category.id == category.id))
        await session.flush()


async def test_user_can_add_listing_to_favorites_only_once(session: AsyncSession) -> None:
    user = await make_user(session)
    listing = await make_listing(session)
    session.add(Favorite(user_id=user.id, listing_id=listing.id))
    await session.commit()

    with pytest.raises(IntegrityError):
        session.add(Favorite(user_id=user.id, listing_id=listing.id))
        await session.flush()


async def test_buyer_has_single_conversation_per_listing(session: AsyncSession) -> None:
    conversation = await make_conversation(session)

    with pytest.raises(IntegrityError):
        session.add(Conversation(
            listing_id=conversation.listing_id, buyer_id=conversation.buyer_id, seller_id=conversation.seller_id
        ))
        await session.flush()


async def test_messages_are_returned_in_chronological_order(session: AsyncSession) -> None:
    conversation = await make_conversation(session)
    now = datetime.now(UTC)
    await make_message(session, conversation, body="later", created_at=now)
    await make_message(session, conversation, body="earlier", created_at=now - timedelta(minutes=1))

    reloaded = await session.scalar(
        select(Conversation)
        .where(Conversation.id == conversation.id)
        .options(selectinload(Conversation.messages))
        .execution_options(populate_existing=True)
    )

    assert [message.body for message in reloaded.messages] == ["earlier", "later"]
    assert reloaded.has_participant(reloaded.buyer_id)
    assert reloaded.has_participant(reloaded.seller_id)
    assert not reloaded.has_participant((await make_user(session)).id)


async def test_deleting_user_removes_their_listings(session: AsyncSession) -> None:
    listing = await make_listing(session)

    await session.execute(delete(User).where(User.id == listing.user_id))
    await session.commit()

    assert await session.get(type(listing), listing.id, populate_existing=True) is None
