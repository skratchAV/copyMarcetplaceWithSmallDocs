"""
Похожие объявления для карточки: из той же рубрики, что и просматриваемое.
Выше те, у которых совпадает тип предложения и бренд, затем — чья цена в MDL ближе, затем новые.
"""

from typing import Any

from sqlalchemy import ColumnElement, Select, and_, case, exists, func, select
from sqlalchemy.orm import aliased, joinedload, selectinload

from app.catalog.personalized_order import price_in_mdl
from app.models import Listing, ListingAttribute, ListingAttributeValue

SIMILAR_LISTINGS_LIMIT = 8


def similar_listings_query(source: Listing) -> Select[tuple[Listing]]:
    return (
        select(Listing)
        .where(Listing.visible_in_catalog(), Listing.category_id == source.category_id, Listing.id != source.id)
        .order_by(*_similarity_order(source), Listing.published_at.desc(), Listing.id.desc())
        .limit(SIMILAR_LISTINGS_LIMIT)
        .options(joinedload(Listing.location), selectinload(Listing.images))
    )


def _similarity_order(source: Listing) -> list[ColumnElement[Any]]:
    same_offer_type = case((Listing.offer_type == source.offer_type, 0), else_=1)
    same_brand = case((_shares_brand(source), 0), else_=1)
    return [same_offer_type.asc(), same_brand.asc(), _price_distance(source).asc().nulls_last()]


def _shares_brand(source: Listing) -> ColumnElement[bool]:
    source_brand = aliased(ListingAttributeValue)
    listing_brand = aliased(ListingAttributeValue)
    return (
        exists()
        .where(
            source_brand.listing_id == source.id,
            ListingAttribute.id == source_brand.listing_attribute_id,
            ListingAttribute.is_brand,
            listing_brand.listing_id == Listing.id,
            listing_brand.listing_attribute_option_id == source_brand.listing_attribute_option_id,
        )
        .correlate(Listing)
    )


def _price_distance(source: Listing) -> ColumnElement[Any]:
    """Во сколько раз различаются цены (модуль логарифма отношения); без цены у любой из сторон — NULL."""
    source_listing = aliased(Listing)
    source_price = (
        select(price_in_mdl(source_listing.price, source_listing.currency))
        .where(source_listing.id == source.id)
        .scalar_subquery()
    )
    price = price_in_mdl(Listing.price, Listing.currency)
    return case(
        (and_(source_price.is_not(None), price.is_not(None)), func.abs(func.ln(price / source_price))),
        else_=None,
    )
