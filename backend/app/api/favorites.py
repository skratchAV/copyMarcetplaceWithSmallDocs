"""Избранное вошедшего пользователя."""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload, selectinload

from app import presenters
from app.api.listings import LISTING_ID
from app.auth import CurrentUser
from app.database import DbSession
from app.errors import InvalidInput
from app.models import Favorite, Listing
from app.pagination import page_number, paginate, paginated_payload

FAVORITES_PER_PAGE = 24

router = APIRouter()


@router.put("/favorites/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_favorite(listing_id: str, session: DbSession, user: CurrentUser) -> Response:
    listing = None
    if LISTING_ID.fullmatch(listing_id):
        listing = await session.scalar(select(Listing).where(Listing.id == int(listing_id), Listing.visible_in_catalog()))
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    if listing.user_id == user.id:
        raise InvalidInput({"listing": ["You cannot add your own listing to favorites."]})
    await session.execute(
        insert(Favorite).values(user_id=user.id, listing_id=listing.id).on_conflict_do_nothing()
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/favorites/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favorite(listing_id: str, session: DbSession, user: CurrentUser) -> Response:
    if LISTING_ID.fullmatch(listing_id):
        await session.execute(
            delete(Favorite).where(Favorite.user_id == user.id, Favorite.listing_id == int(listing_id))
        )
        await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/favorites")
async def list_favorites(request: Request, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    query = (
        select(Listing)
        .join(Favorite, Favorite.listing_id == Listing.id)
        .where(Favorite.user_id == user.id, Listing.not_deleted())
        .order_by(Favorite.created_at.desc(), Favorite.id.desc())
        .options(joinedload(Listing.location), selectinload(Listing.images))
    )
    page = await paginate(session, query, page_number(request.query_params.get("page")), FAVORITES_PER_PAGE)
    now = datetime.now(UTC)
    data = [
        {**presenters.listing_summary(listing, is_favorite=True), "is_available": listing.is_visible_in_catalog(now)}
        for listing in page.items
    ]
    return paginated_payload(request, page, data)
