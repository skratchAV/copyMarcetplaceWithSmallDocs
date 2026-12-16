from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Favorite


async def favorite_listing_ids(session: AsyncSession, user_id: int | None, listing_ids: Iterable[int]) -> set[int]:
    """Какие из объявлений пользователь добавил в избранное; гостю — ничего."""
    ids = list(listing_ids)
    if user_id is None or not ids:
        return set()
    rows = await session.scalars(
        select(Favorite.listing_id).where(Favorite.user_id == user_id, Favorite.listing_id.in_(ids))
    )
    return set(rows)
