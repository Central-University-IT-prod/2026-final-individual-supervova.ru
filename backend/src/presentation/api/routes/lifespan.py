from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.infrastructure.config.settings import Settings
from src.infrastructure.logging import configure_logging
from src.infrastructure.persistence.clickhouse.migrations.migrator import run_clickhouse_migrations
from src.infrastructure.seed import ensure_admin

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    dishka = application.state.dishka_container
    settings = await dishka.get(Settings)
    run_clickhouse_migrations(settings)
    sessionmaker = await dishka.get(async_sessionmaker[AsyncSession])
    await ensure_admin(sessionmaker, settings)
    await logger.ainfo("Application started")
    yield
