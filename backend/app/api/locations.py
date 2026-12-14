from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from app import presenters
from app.database import DbSession
from app.models import Location

router = APIRouter()


@router.get("/locations")
async def location_tree(session: DbSession) -> dict[str, Any]:
    locations = await session.scalars(select(Location).order_by(Location.position, Location.id))
    return {"data": presenters.nested_tree(locations)}
