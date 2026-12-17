import re
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app import presenters
from app.auth import CurrentUser, OptionalUser
from app.catalog.favorites import favorite_listing_ids
from app.catalog.listing_search import catalog_listings_query, read_catalog_search
from app.catalog.publishing import publish_listing, validate_listing
from app.catalog.similar_listings import similar_listings_query
from app.database import DbSession
from app.models import Listing, ListingAttributeValue
from app.pagination import page_number, paginate, paginated_payload
from app.request_input import read_json_object, read_query

# Не больше 18 цифр: более длинный id не влезает в bigint, и PostgreSQL ответил бы ошибкой вместо 404.
LISTING_ID = re.compile(r"[0-9]{1,18}")
MY_LISTINGS_PER_PAGE = 20

CARD_RELATIONS = (
    joinedload(Listing.category),
    joinedload(Listing.location),
    joinedload(Listing.author),
    selectinload(Listing.images),
    selectinload(Listing.attribute_values).options(
        joinedload(ListingAttributeValue.listing_attribute),
        joinedload(ListingAttributeValue.option),
    ),
)

router = APIRouter()


@router.get("/listings")
async def search_listings(request: Request, session: DbSession, viewer: OptionalUser) -> dict[str, Any]:
    search = await read_catalog_search(session, read_query(request))
    viewer_id = viewer.id if viewer else None
    query = await catalog_listings_query(session, search, viewer_id)
    query = query.options(joinedload(Listing.location), selectinload(Listing.images))
    page = await paginate(session, query, search.page, search.params.per_page)
    favorite_ids = await favorite_listing_ids(session, viewer_id, (item.id for item in page.items))
    data = [presenters.listing_summary(item, is_favorite=item.id in favorite_ids) for item in page.items]
    return paginated_payload(request, page, data)


@router.get("/listings/{listing_id}")
async def show_listing(listing_id: str, session: DbSession, viewer: OptionalUser) -> dict[str, Any]:
    """Снятые с публикации объявления видит только их автор; остальным — 404, как будто их нет."""
    listing = await _load_card(session, listing_id) if LISTING_ID.fullmatch(listing_id) else None
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    is_author = viewer is not None and viewer.id == listing.user_id
    if not is_author and not listing.is_visible_in_catalog(datetime.now(UTC)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    if not is_author:
        await _count_view(session, listing)
    favorite_ids = await favorite_listing_ids(session, viewer.id if viewer else None, [listing.id])
    return {"data": presenters.listing_card(listing, is_favorite=listing.id in favorite_ids)}


@router.get("/listings/{listing_id}/similar")
async def similar_listings(listing_id: str, session: DbSession, viewer: OptionalUser) -> dict[str, Any]:
    """Похожие показываются только у объявления, которое зритель может открыть; просмотр не засчитывается."""
    source = await _load_card(session, listing_id) if LISTING_ID.fullmatch(listing_id) else None
    is_author = source is not None and viewer is not None and viewer.id == source.user_id
    if source is None or (not is_author and not source.is_visible_in_catalog(datetime.now(UTC))):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    listings = list(await session.scalars(similar_listings_query(source)))
    viewer_id = viewer.id if viewer else None
    favorite_ids = await favorite_listing_ids(session, viewer_id, (item.id for item in listings))
    return {"data": [presenters.listing_summary(item, is_favorite=item.id in favorite_ids) for item in listings]}


@router.get("/me/listings")
async def my_listings(request: Request, session: DbSession, author: CurrentUser) -> dict[str, Any]:
    """Все объявления автора, кроме удалённых, — и активные, и снятые; новые сверху."""
    query = (
        select(Listing)
        .where(Listing.user_id == author.id, Listing.not_deleted())
        .order_by(Listing.created_at.desc(), Listing.id.desc())
        .options(joinedload(Listing.location), selectinload(Listing.images))
    )
    page = await paginate(session, query, page_number(request.query_params.get("page")), MY_LISTINGS_PER_PAGE)
    now = datetime.now(UTC)
    return paginated_payload(request, page, [presenters.own_listing(listing, now) for listing in page.items])


@router.post("/listings", status_code=status.HTTP_201_CREATED)
async def create_listing(request: Request, session: DbSession, author: CurrentUser) -> dict[str, Any]:
    valid = await validate_listing(session, await read_json_object(request))
    listing = await publish_listing(session, author, valid)
    await session.commit()
    return {"data": presenters.listing_card(await _load_card(session, str(listing.id)))}


async def _load_card(session: AsyncSession, listing_id: str) -> Listing | None:
    return await session.scalar(
        select(Listing)
        .where(Listing.id == int(listing_id), Listing.not_deleted())
        .options(*CARD_RELATIONS)
        .execution_options(populate_existing=True)
    )


async def _count_view(session: AsyncSession, listing: Listing) -> None:
    """Просмотр не должен менять дату изменения объявления, поэтому updated_at оставляем как есть.
    Счётчик в загруженном объекте ORM обновляет сама вместе с запросом."""
    await session.execute(
        update(Listing)
        .where(Listing.id == listing.id)
        .values(views_count=Listing.views_count + 1, updated_at=Listing.updated_at)
    )
    await session.commit()
