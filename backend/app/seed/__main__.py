"""Заполняет базу справочниками и демо-объявлениями: python -m app.seed"""

import asyncio

from app.database import SessionFactory, engine
from app.seed.demo_listings import seed_demo_listings
from app.seed.reference_data import seed_reference_data


async def main() -> None:
    async with SessionFactory() as session:
        await seed_reference_data(session)
        await seed_demo_listings(session)
        await session.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
