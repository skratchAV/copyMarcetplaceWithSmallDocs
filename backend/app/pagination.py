import math
from dataclasses import dataclass
from typing import Any

from fastapi import Request
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Page[Item]:
    items: list[Item]
    total: int
    number: int
    size: int

    @property
    def last_number(self) -> int:
        return max(1, math.ceil(self.total / self.size))


def page_number(raw: Any) -> int:
    """Неверный номер страницы — первая страница, а не ошибка: так ведут себя ссылки каталога."""
    try:
        number = int(raw)
    except (TypeError, ValueError):
        return 1
    return max(number, 1)


async def paginate(session: AsyncSession, query: Select, number: int, size: int) -> Page:
    total = await session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    items = (await session.scalars(query.limit(size).offset((number - 1) * size))).all()
    return Page(items=list(items), total=total or 0, number=number, size=size)


def paginated_payload(request: Request, page: Page, data: list[dict[str, Any]]) -> dict[str, Any]:
    def page_url(number: int) -> str:
        return str(request.url.include_query_params(page=number))

    first_item = (page.number - 1) * page.size + 1
    return {
        "data": data,
        "links": {
            "first": page_url(1),
            "last": page_url(page.last_number),
            "prev": page_url(page.number - 1) if page.number > 1 else None,
            "next": page_url(page.number + 1) if page.number < page.last_number else None,
        },
        "meta": {
            "current_page": page.number,
            "from": first_item if data else None,
            "last_page": page.last_number,
            "path": str(request.url.replace(query="")),
            "per_page": page.size,
            "to": first_item + len(data) - 1 if data else None,
            "total": page.total,
        },
    }
