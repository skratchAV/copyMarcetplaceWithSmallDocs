"""
Поиск объявлений в каталоге.
Рубрика и местоположение включают своих потомков: «Транспорт» показывает и легковые, и мотоциклы.
Фильтры по характеристикам передаются как filters[slug]=id варианта (или несколько через запятую),
filters[slug][min|max]=число, filters[slug]=1|0 для да/нет и действуют только вместе с category.
Фильтры по характеристикам, которых нет среди фильтруемых у рубрики, игнорируются —
ссылка с устаревшим фильтром не должна ломать каталог.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from pydantic import BaseModel, Field, NonNegativeInt
from sqlalchemy import ColumnElement, Select, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.catalog.hierarchy import self_and_descendant_ids
from app.catalog.personalized_order import personalized_order
from app.enums import Currency, ListingAttributeType, OfferType
from app.errors import ErrorBag
from app.models import Category, CategoryListingAttribute, Listing, ListingAttribute, ListingAttributeValue, Location
from app.pagination import page_number

type CatalogSort = Literal["newest", "price_asc", "price_desc"]
PRICE_SORTS = ("price_asc", "price_desc")
TRUTHY_FLAGS = frozenset({"1", "true", "on", "yes"})


class CatalogSearchParams(BaseModel):
    category: str | None = None
    location: str | None = None
    offer_type: OfferType | None = None
    q: str | None = Field(None, max_length=100)
    currency: Currency | None = None
    price_min: NonNegativeInt | None = None
    price_max: NonNegativeInt | None = None
    filters: dict[str, Any] | None = None
    sort: CatalogSort | None = None
    per_page: int = Field(20, ge=1, le=50)


@dataclass(frozen=True)
class CatalogSearch:
    params: CatalogSearchParams
    category: Category | None
    location: Location | None
    page: int


async def read_catalog_search(session: AsyncSession, query: dict[str, Any]) -> CatalogSearch:
    bag = ErrorBag()
    params = bag.parse(CatalogSearchParams, query)
    category = location = None
    if params is not None:
        _require_currency_for_price_criteria(bag, params)
        category = await _find_by_slug(session, bag, Category, "category", params.category)
        location = await _find_by_slug(session, bag, Location, "location", params.location)
    bag.raise_if_any()
    return CatalogSearch(params=params, category=category, location=location, page=page_number(query.get("page")))


def _require_currency_for_price_criteria(bag: ErrorBag, params: CatalogSearchParams) -> None:
    """Цены хранятся в разных валютах, поэтому диапазон и сортировка по цене имеют смысл только внутри одной."""
    if params.currency is not None:
        return
    if params.price_min is not None or params.price_max is not None:
        bag.add("currency", "The currency field is required when price min / price max is present.")
    elif params.sort in PRICE_SORTS:
        bag.add("currency", f"The currency field is required when sort is {params.sort}.")


async def _find_by_slug[Node: (Category, Location)](
    session: AsyncSession, bag: ErrorBag, model: type[Node], field: str, slug: str | None
) -> Node | None:
    if slug is None:
        return None
    node = await session.scalar(select(model).where(model.slug == slug))
    if node is None:
        bag.add(field, f"The selected {field} is invalid.")
    return node


async def catalog_listings_query(
    session: AsyncSession, search: CatalogSearch, viewer_id: int | None = None
) -> Select[tuple[Listing]]:
    """Без явной сортировки вошедший пользователь получает порядок по своему избранному."""
    params = search.params
    query = select(Listing).where(Listing.visible_in_catalog())
    if search.category is not None:
        query = query.where(Listing.category_id.in_(self_and_descendant_ids(Category, search.category.id)))
        for condition in await _attribute_filter_conditions(session, search.category, params.filters or {}):
            query = query.where(condition)
    if search.location is not None:
        query = query.where(Listing.location_id.in_(self_and_descendant_ids(Location, search.location.id)))
    if params.offer_type is not None:
        query = query.where(Listing.offer_type == params.offer_type)
    if params.q is not None:
        query = query.where(
            or_(Listing.title.icontains(params.q, autoescape=True), Listing.description.icontains(params.q, autoescape=True))
        )
    if params.currency is not None:
        query = query.where(Listing.currency == params.currency)
        if params.price_min is not None:
            query = query.where(Listing.price >= params.price_min)
        if params.price_max is not None:
            query = query.where(Listing.price <= params.price_max)
    if viewer_id is not None and params.sort is None:
        return query.order_by(*personalized_order(viewer_id))
    return query.order_by(*_sort_order(params.sort), Listing.id.desc())


def _sort_order(sort: CatalogSort | None) -> list[ColumnElement[Any]]:
    match sort:
        case "price_asc":
            return [Listing.price.asc()]
        case "price_desc":
            return [Listing.price.desc()]
        case "newest" | None:
            return [Listing.published_at.desc()]


async def _attribute_filter_conditions(
    session: AsyncSession, category: Category, filters: dict[str, Any]
) -> list[ColumnElement[bool]]:
    filterable_links = await session.scalars(
        select(CategoryListingAttribute)
        .where(CategoryListingAttribute.category_id == category.id, CategoryListingAttribute.is_filterable)
        .options(joinedload(CategoryListingAttribute.attribute))
    )
    filterable_by_slug = {link.attribute.slug: link.attribute for link in filterable_links}
    conditions = []
    for slug, criterion in filters.items():
        attribute = filterable_by_slug.get(slug)
        if attribute is None or criterion is None:
            continue
        conditions.append(
            exists().where(
                ListingAttributeValue.listing_id == Listing.id,
                ListingAttributeValue.listing_attribute_id == attribute.id,
                *_value_conditions(attribute, criterion),
            )
        )
    return conditions


def _value_conditions(attribute: ListingAttribute, criterion: Any) -> list[ColumnElement[bool]]:
    match attribute.type:
        case ListingAttributeType.SELECT:
            return [ListingAttributeValue.listing_attribute_option_id.in_(_option_ids(criterion))]
        case ListingAttributeType.NUMBER:
            return _number_range(criterion)
        case ListingAttributeType.BOOLEAN:
            return [ListingAttributeValue.value_boolean == (str(criterion).lower() in TRUTHY_FLAGS)]
        case ListingAttributeType.TEXT:
            if not isinstance(criterion, str):
                return []
            return [ListingAttributeValue.value_text.icontains(criterion, autoescape=True)]


def _option_ids(criterion: Any) -> list[int]:
    raw_ids = criterion.values() if isinstance(criterion, dict) else str(criterion).split(",")
    return [int(raw) for raw in raw_ids if isinstance(raw, str) and raw.strip().isdigit() and int(raw) > 0]


def _number_range(criterion: Any) -> list[ColumnElement[bool]]:
    if not isinstance(criterion, dict):
        return []
    conditions = []
    if (minimum := _finite_number(criterion.get("min"))) is not None:
        conditions.append(ListingAttributeValue.value_number >= minimum)
    if (maximum := _finite_number(criterion.get("max"))) is not None:
        conditions.append(ListingAttributeValue.value_number <= maximum)
    return conditions


def _finite_number(raw: Any) -> Decimal | None:
    if not isinstance(raw, str):
        return None
    try:
        number = Decimal(raw)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None
