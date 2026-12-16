import os
from collections.abc import AsyncIterator, Iterator

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import BACKEND_DIR, settings
from app.database import get_session
from app.main import app
from app.models import Base
from app.rate_limit import auth_attempts, message_attempts
from app.seed.reference_data import seed_reference_data

# Тесты работают с отдельной базой <имя>_test, чтобы не стирать данные разработки.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", f"{settings.database_url}_test")

test_engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
TestSession = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["database_url"] = TEST_DATABASE_URL
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture(autouse=True)
async def empty_database() -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    async with test_engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def fresh_auth_attempts() -> Iterator[None]:
    auth_attempts.reset()
    message_attempts.reset()
    yield


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    async with TestSession() as session:
        yield session


@pytest.fixture
async def reference_data(session: AsyncSession) -> None:
    await seed_reference_data(session)
    await session.commit()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async def test_session() -> AsyncIterator[AsyncSession]:
        async with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()
