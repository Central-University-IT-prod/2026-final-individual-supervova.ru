from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
import sqlalchemy
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from src.infrastructure.config.settings import Settings
from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


@pytest.fixture(scope="session", autouse=True)
async def test_engine() -> AsyncIterator[AsyncEngine]:
    settings = Settings()
    engine = create_async_engine(
        settings.database_url.get_secret_value(),
        echo=settings.POSTGRES_ECHO,
        poolclass=NullPool,
    )
    async with engine.begin() as conn:
        await conn.execute(sqlalchemy.text("DROP SCHEMA public CASCADE"))
        await conn.execute(sqlalchemy.text("CREATE SCHEMA public"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def test_session_maker(test_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(test_engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def test_session(uow: SqlAlchemyUnitOfWork) -> AsyncIterator[AsyncSession]:
    async with uow as u:
        yield u.session


@pytest_asyncio.fixture
async def uow(test_engine: AsyncEngine) -> AsyncIterator[SqlAlchemyUnitOfWork]:
    async with test_engine.connect() as conn:
        trans = await conn.begin()

        session_maker = async_sessionmaker(
            bind=conn,
            expire_on_commit=False,
            class_=AsyncSession,
        )

        uow = SqlAlchemyUnitOfWork(session_maker)

        try:
            yield uow
        finally:
            await trans.rollback()
