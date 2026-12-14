"""
Публикация нового объявления. Набор обязательных характеристик зависит от рубрики,
поэтому attribute_values (slug → значение) проверяются по выбранной рубрике.
Модерации пока нет, поэтому объявление сразу становится активным:
в статусе moderation его некому было бы одобрить и оно не попало бы в каталог.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.catalog.hierarchy import category_accepts_listings
from app.enums import Currency, ListingAttributeType, ListingStatus, OfferType, PriceType
from app.errors import ErrorBag
from app.models import (
    Category,
    CategoryListingAttribute,
    Listing,
    ListingAttribute,
    ListingAttributeValue,
    Location,
    User,
)

MAX_PRICE = 1_000_000_000
MAX_TEXT_VALUE_LENGTH = 255
BOOLEAN_INPUTS = {True: True, False: False, 1: True, 0: False, "1": True, "0": False}


class ListingSubmission(BaseModel):
    category_id: int
    location_id: int
    offer_type: OfferType
    title: str = Field(max_length=120)
    description: str = Field(max_length=5000)
    price_type: PriceType
    price: int | None = Field(None, ge=0, le=MAX_PRICE)
    currency: Currency | None = None
    attribute_values: dict[str, Any] = Field(default_factory=dict)

    @field_validator("attribute_values", mode="before")
    @classmethod
    def accept_empty_json_array(cls, value: Any) -> Any:
        return _as_mapping(value) if isinstance(value, list) else value


@dataclass(frozen=True)
class ValidListing:
    submission: ListingSubmission
    attribute_values: list[tuple[ListingAttribute, Any]]


async def validate_listing(session: AsyncSession, data: dict[str, Any]) -> ValidListing:
    bag = ErrorBag()
    submission = bag.parse(ListingSubmission, data)
    category = await _category_with_attributes(session, data.get("category_id"))
    await _check_references_exist(session, bag, data, category)
    if submission is not None:
        _check_price(bag, submission)
    attribute_values = []
    if category is not None:
        if not await category_accepts_listings(session, category):
            bag.add("category_id", "Listings can only be placed in an active category without subcategories.")
        attribute_values = _check_attribute_values(bag, category, _as_mapping(data.get("attribute_values")))
    bag.raise_if_any()
    return ValidListing(submission=submission, attribute_values=attribute_values)


async def publish_listing(session: AsyncSession, author: User, valid: ValidListing) -> Listing:
    submission = valid.submission
    now = datetime.now(UTC)
    listing = Listing(
        user_id=author.id,
        category_id=submission.category_id,
        location_id=submission.location_id,
        offer_type=submission.offer_type,
        title=submission.title,
        description=submission.description,
        price=submission.price,
        currency=submission.currency,
        price_type=submission.price_type,
        status=ListingStatus.ACTIVE,
        published_at=now,
        expires_at=now + timedelta(days=Listing.PUBLICATION_DAYS),
        views_count=0,
    )
    session.add(listing)
    await session.flush()
    session.add_all(
        ListingAttributeValue(
            listing_id=listing.id,
            listing_attribute_id=attribute.id,
            **{attribute.type.value_column: value},
        )
        for attribute, value in valid.attribute_values
    )
    await session.flush()
    return listing


def _as_mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        return {str(index): item for index, item in enumerate(value)}
    return {}


def _as_id(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and value.isdigit() and len(value) <= 18:
        return int(value)
    return None


async def _category_with_attributes(session: AsyncSession, raw_id: Any) -> Category | None:
    category_id = _as_id(raw_id)
    if category_id is None:
        return None
    return await session.scalar(
        select(Category)
        .where(Category.id == category_id)
        .options(
            selectinload(Category.attribute_links)
            .selectinload(CategoryListingAttribute.attribute)
            .selectinload(ListingAttribute.options)
        )
    )


async def _check_references_exist(
    session: AsyncSession, bag: ErrorBag, data: dict[str, Any], category: Category | None
) -> None:
    if data.get("category_id") is not None and category is None and not bag.has("category_id"):
        bag.add("category_id", "The selected category id is invalid.")
    location_id = _as_id(data.get("location_id"))
    if location_id is not None and not await session.scalar(select(exists().where(Location.id == location_id))):
        bag.add("location_id", "The selected location id is invalid.")


def _check_price(bag: ErrorBag, submission: ListingSubmission) -> None:
    if submission.price_type == PriceType.FREE:
        submission.price = None
        submission.currency = None
        return
    if submission.price is None and not bag.has("price"):
        bag.add("price", "The price field is required.")
    if submission.currency is None and not bag.has("currency"):
        bag.add("currency", "The currency field is required.")


def _check_attribute_values(
    bag: ErrorBag, category: Category, submitted: dict[str, Any]
) -> list[tuple[ListingAttribute, Any]]:
    known_slugs = {link.attribute.slug for link in category.attribute_links}
    for unknown_slug in submitted.keys() - known_slugs:
        bag.add(f"attribute_values.{unknown_slug}", f"The category has no attribute [{unknown_slug}].")

    accepted = []
    for link in category.attribute_links:
        attribute = link.attribute
        field = f"attribute_values.{attribute.slug}"
        raw = submitted.get(attribute.slug)
        if raw is None:
            if link.is_required:
                bag.add(field, f"The {field} field is required.")
            continue
        value, problem = _attribute_value(attribute, raw)
        if problem is not None:
            bag.add(field, problem.format(field=field))
        else:
            accepted.append((attribute, value))
    return accepted


def _attribute_value(attribute: ListingAttribute, raw: Any) -> tuple[Any, str | None]:
    match attribute.type:
        case ListingAttributeType.SELECT:
            option_id = _as_id(raw)
            if option_id is None or option_id not in {option.id for option in attribute.options}:
                return None, "The selected {field} is invalid."
            return option_id, None
        case ListingAttributeType.NUMBER:
            return _number_value(raw)
        case ListingAttributeType.TEXT:
            if not isinstance(raw, str):
                return None, "The {field} field must be a string."
            if len(raw) > MAX_TEXT_VALUE_LENGTH:
                return None, f"The {{field}} field must not be greater than {MAX_TEXT_VALUE_LENGTH} characters."
            return raw, None
        case ListingAttributeType.BOOLEAN:
            if isinstance(raw, (bool, int, str)) and raw in BOOLEAN_INPUTS:
                return BOOLEAN_INPUTS[raw], None
            return None, "The {field} field must be true or false."


def _number_value(raw: Any) -> tuple[Decimal | None, str | None]:
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        return None, "The {field} field must be a number."
    try:
        number = Decimal(str(raw))
    except InvalidOperation:
        return None, "The {field} field must be a number."
    if not number.is_finite():
        return None, "The {field} field must be a number."
    if number < 0:
        return None, "The {field} field must be at least 0."
    if number > ListingAttributeValue.MAX_NUMBER:
        return None, f"The {{field}} field must not be greater than {ListingAttributeValue.MAX_NUMBER}."
    return number, None
