"""
Персональный порядок каталога по избранному пользователя.
Профиль считается отдельно для каждой пары «рубрика + тип предложения» избранного: желание купить дёшево
не должно задавать порядок объявлений «продам». Профиль — ценовой диапазон избранного в MDL и бренды избранного.
"""

from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, Numeric, and_, case, cast, exists, func, literal, or_, select
from sqlalchemy.orm import aliased

from app.config import settings
from app.enums import Currency
from app.models import Favorite, Listing, ListingAttribute, ListingAttributeValue

PRICE_RANGE_STRETCH = Decimal("1.2")
BRAND_BONUS = Decimal("0.3")
# Оценка близости цены падает до нуля, когда цена дальше границы диапазона в 2 раза.
ZERO_CLOSENESS_RATIO = Decimal(2)


def price_in_mdl(price: ColumnElement, currency: ColumnElement) -> ColumnElement[Decimal | None]:
    amount = cast(price, Numeric)
    return case(
        (price <= 0, None),
        (currency == Currency.MDL, amount),
        (currency == Currency.EUR, amount * literal(settings.mdl_per_eur, Numeric)),
        (currency == Currency.USD, amount * literal(settings.mdl_per_usd, Numeric)),
        else_=None,
    )


def personalized_order(viewer_id: int) -> list[ColumnElement[Any]]:
    relevance = _price_closeness(viewer_id) + _brand_bonus(viewer_id)
    return [func.round(relevance, 1).desc(), Listing.published_at.desc(), Listing.id.desc()]


def _same_profile_favorites(viewer_id: int, favorite_listing: type[Listing]) -> list[ColumnElement[bool]]:
    return [
        Favorite.user_id == viewer_id,
        favorite_listing.id == Favorite.listing_id,
        favorite_listing.deleted_at.is_(None),
        favorite_listing.category_id == Listing.category_id,
        favorite_listing.offer_type == Listing.offer_type,
    ]


def _price_closeness(viewer_id: int) -> ColumnElement[Decimal]:
    """Без избранного той же рубрики и типа предложения агрегаты пусты (NULL) — близость 0."""
    favorite_listing = aliased(Listing)
    favorite_price = price_in_mdl(favorite_listing.price, favorite_listing.currency)
    lowest = func.min(favorite_price) / literal(PRICE_RANGE_STRETCH, Numeric)
    highest = func.max(favorite_price) * literal(PRICE_RANGE_STRETCH, Numeric)
    price = price_in_mdl(Listing.price, Listing.currency)
    halving = func.ln(literal(ZERO_CLOSENESS_RATIO, Numeric))
    closeness = case(
        (or_(price.is_(None), lowest.is_(None)), literal(Decimal(0), Numeric)),
        (price > highest, func.greatest(0, 1 - func.ln(price / highest) / halving)),
        (price < lowest, func.greatest(0, 1 - func.ln(lowest / price) / halving)),
        else_=literal(Decimal(1), Numeric),
    )
    return (
        select(closeness)
        .select_from(Favorite, favorite_listing)
        .where(*_same_profile_favorites(viewer_id, favorite_listing))
        .correlate(Listing)
        .scalar_subquery()
    )


def _brand_bonus(viewer_id: int) -> ColumnElement[Decimal]:
    favorite_listing = aliased(Listing)
    favorite_brand = aliased(ListingAttributeValue)
    listing_brand = aliased(ListingAttributeValue)
    shares_favorite_brand = (
        exists()
        .where(*_same_profile_favorites(viewer_id, favorite_listing))
        .where(
            favorite_brand.listing_id == favorite_listing.id,
            ListingAttribute.id == favorite_brand.listing_attribute_id,
            ListingAttribute.is_brand,
            listing_brand.listing_id == Listing.id,
            listing_brand.listing_attribute_option_id == favorite_brand.listing_attribute_option_id,
        )
        .correlate(Listing)
    )
    has_price = price_in_mdl(Listing.price, Listing.currency).is_not(None)
    return case(
        (and_(has_price, shares_favorite_brand), literal(BRAND_BONUS, Numeric)),
        else_=literal(Decimal(0), Numeric),
    )
