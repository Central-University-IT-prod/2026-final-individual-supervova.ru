from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from clickhouse_migrations.clickhouse_cluster import ClickhouseCluster

if TYPE_CHECKING:
    from src.infrastructure.config.settings import Settings

MIGRATIONS_PATH = Path(__file__).parent / "versions"


def run_clickhouse_migrations(settings: Settings) -> None:
    cluster = ClickhouseCluster(
        db_host=settings.CLICKHOUSE_HOST,
        db_port=str(settings.CLICKHOUSE_PORT),
        db_user=settings.CLICKHOUSE_USER,
        db_password=settings.CLICKHOUSE_PASSWORD.get_secret_value(),
        db_name=settings.CLICKHOUSE_DB,
    )
    cluster.migrate(db_name=settings.CLICKHOUSE_DB, migration_path=MIGRATIONS_PATH)
