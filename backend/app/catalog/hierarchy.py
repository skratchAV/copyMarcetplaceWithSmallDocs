"""Рубрики и местоположения образуют деревья: «Транспорт → Легковые», «Кишинёв → Ботаника»."""

from sqlalchemy import Select, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, Location

type TreeModel = type[Category] | type[Location]


def self_and_descendant_ids(model: TreeModel, root_id: int) -> Select[tuple[int]]:
    tree = select(model.id).where(model.id == root_id).cte(recursive=True)
    tree = tree.union_all(select(model.id).where(model.parent_id == tree.c.id))
    return select(tree.c.id)


async def has_children(session: AsyncSession, model: TreeModel, node_id: int) -> bool:
    return bool(await session.scalar(select(exists().where(model.parent_id == node_id))))


async def ancestors_and_self[Node: (Category, Location)](session: AsyncSession, node: Node) -> list[Node]:
    chain = [node]
    while chain[0].parent_id is not None:
        chain.insert(0, await session.get_one(type(node), chain[0].parent_id))
    return chain


async def category_accepts_listings(session: AsyncSession, category: Category) -> bool:
    """Объявления размещаются только в активной рубрике без подрубрик."""
    return category.is_active and not await has_children(session, Category, category.id)
