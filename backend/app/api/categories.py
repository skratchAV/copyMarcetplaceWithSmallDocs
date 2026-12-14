from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app import presenters
from app.catalog.hierarchy import ancestors_and_self, category_accepts_listings
from app.database import DbSession
from app.models import Category, CategoryListingAttribute, ListingAttribute

router = APIRouter()


@router.get("/categories")
async def category_tree(session: DbSession) -> dict[str, Any]:
    active = await session.scalars(select(Category).where(Category.is_active).order_by(Category.position, Category.id))
    return {"data": presenters.nested_tree(active)}


@router.get("/categories/{slug}")
async def category_page(slug: str, session: DbSession) -> dict[str, Any]:
    """Страница рубрики: путь до неё, подрубрики и характеристики для формы объявления и фильтров."""
    category = await session.scalar(
        select(Category)
        .where(Category.slug == slug, Category.is_active)
        .options(
            selectinload(Category.attribute_links)
            .selectinload(CategoryListingAttribute.attribute)
            .selectinload(ListingAttribute.options)
        )
    )
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    active_children = await session.scalars(
        select(Category)
        .where(Category.parent_id == category.id, Category.is_active)
        .order_by(Category.position, Category.id)
    )
    return {
        "data": presenters.category_details(
            category,
            breadcrumbs=await ancestors_and_self(session, category),
            active_children=list(active_children),
            accepts_listings=await category_accepts_listings(session, category),
        )
    }
