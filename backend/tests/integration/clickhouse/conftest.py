from __future__ import annotations

import uuid
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from asynch.connection import Connection

MIGRATIONS_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent
    / "src"
    / "infrastructure"
    / "persistence"
    / "clickhouse"
    / "migrations"
    / "versions"
)


@pytest.fixture
async def clickhouse_conn() -> AsyncIterator[Connection]:
    from asynch import Connection as AsynchConnection
    from clickhouse_migrations.clickhouse_cluster import ClickhouseCluster

    from src.infrastructure.config.settings import Settings

    settings = Settings()
    db_name = f"test_{uuid.uuid4().hex}"

    cluster = ClickhouseCluster(
        db_host=settings.CLICKHOUSE_HOST,
        db_port=str(settings.CLICKHOUSE_PORT),
        db_user=settings.CLICKHOUSE_USER,
        db_password=settings.CLICKHOUSE_PASSWORD.get_secret_value(),
    )
    cluster.migrate(
        db_name=db_name,
        migration_path=str(MIGRATIONS_PATH),
        create_db_if_no_exists=True,
    )

    async with AsynchConnection(
        host=settings.CLICKHOUSE_HOST,
        port=settings.CLICKHOUSE_PORT,
        user=settings.CLICKHOUSE_USER,
        password=settings.CLICKHOUSE_PASSWORD.get_secret_value(),
        database=db_name,
    ) as conn:
        yield conn

    with cluster.connection("") as sync_conn:
        sync_conn.execute(f'DROP DATABASE IF EXISTS "{db_name}"')
