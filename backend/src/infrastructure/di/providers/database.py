from collections.abc import AsyncIterator

from asynch.connection import Connection
from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.application.ports.decision_cache import DecisionCache
from src.infrastructure.config.settings import Settings
from src.infrastructure.persistence.redis.decision_cache import RedisDecisionCache


class PostgresProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_engine(self, settings: Settings) -> AsyncEngine:
        return create_async_engine(
            settings.database_url.get_secret_value(),
            echo=settings.POSTGRES_ECHO,
            pool_size=5,
            max_overflow=10,
        )

    @provide(scope=Scope.APP)
    async def get_async_sessionmaker(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    @provide(scope=Scope.REQUEST)
    async def get_async_session(self, sessionmaker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session


class ClickHouseProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_connection(self, settings: Settings) -> AsyncIterator[Connection]:
        conn = Connection(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
            user=settings.CLICKHOUSE_USER,
            password=settings.CLICKHOUSE_PASSWORD.get_secret_value(),
            database=settings.CLICKHOUSE_DB,
            client_settings={"async_insert": "1"},
        )
        await conn.connect()
        yield conn
        await conn.close()


class RedisProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_redis(self, settings: Settings) -> Redis:
        return Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)

    @provide(scope=Scope.REQUEST)
    def get_decision_cache(self, redis: Redis) -> DecisionCache:
        return RedisDecisionCache(redis)
