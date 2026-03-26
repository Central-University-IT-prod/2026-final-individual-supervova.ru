import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from asynch.connection import Connection
from dishka import AsyncContainer, Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import setup_dishka
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from src.application.ports.decision_cache import DecisionCache
from src.infrastructure.auth.password_hasher import Argon2PasswordHasher
from src.infrastructure.config.settings import Settings
from src.infrastructure.di.providers import (
    AuthUseCaseProvider,
    ClickHouseGatewayProvider,
    ConflictDomainQueryProvider,
    ConflictDomainRepositoryProvider,
    ConflictDomainUseCaseProvider,
    DecisionQueryProvider,
    DecisionRepositoryProvider,
    DecisionUseCaseProvider,
    EventGatewayProvider,
    EventQueryProvider,
    EventRepositoryProvider,
    EventUseCaseProvider,
    ExperimentQueryProvider,
    ExperimentRepositoryProvider,
    ExperimentReviewRepositoryProvider,
    ExperimentUseCaseProvider,
    FeatureFlagQueryProvider,
    FeatureFlagRepositoryProvider,
    FeatureFlagUseCaseProvider,
    GuardrailQueryProvider,
    GuardrailRepositoryProvider,
    GuardrailUseCaseProvider,
    MetricQueryProvider,
    MetricRepositoryProvider,
    MetricUseCaseProvider,
    NotificationDispatcherProvider,
    NotificationQueryProvider,
    NotificationRepositoryProvider,
    NotificationSendersProvider,
    NotificationUseCaseProvider,
    PasswordHasherProvider,
    RefreshTokenRepositoryProvider,
    ReportQueryProvider,
    ReportUseCaseProvider,
    RevisionRepositoryProvider,
    TargetingRuleParserProvider,
    TokenServiceProvider,
    UnitOfWorkProvider,
    UserQueryProvider,
    UserRepositoryProvider,
    UserUseCaseProvider,
)
from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork
from src.infrastructure.persistence.redis.decision_cache import RedisDecisionCache
from src.presentation.api.main import create_app
from src.presentation.api.routes.lifespan import lifespan

TEST_JWT_SECRET = "test-secret-key-for-e2e-tests-only"
MIGRATIONS_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "src"
    / "infrastructure"
    / "persistence"
    / "clickhouse"
    / "migrations"
    / "versions"
)


class _TestInfraProvider(Provider):
    def __init__(
        self,
        settings: Settings,
        pg_conn: AsyncConnection,
        ch_conn: Connection,
        redis: Redis,
    ) -> None:
        super().__init__()
        self._settings = settings
        self._pg_conn = pg_conn
        self._ch_conn = ch_conn
        self._redis = redis

    @provide(scope=Scope.APP)
    def settings(self) -> Settings:
        return self._settings

    @provide(scope=Scope.APP)
    def sessionmaker(self) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(
            bind=self._pg_conn,
            expire_on_commit=False,
            autoflush=False,
            join_transaction_mode="create_savepoint",
            class_=AsyncSession,
        )

    @provide(scope=Scope.REQUEST)
    async def session(self, sm: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
        async with sm() as s:
            yield s

    @provide(scope=Scope.APP)
    def clickhouse_connection(self) -> Connection:
        return self._ch_conn

    @provide(scope=Scope.APP)
    def redis_client(self) -> Redis:
        return self._redis

    @provide(scope=Scope.REQUEST)
    def decision_cache(self, redis: Redis) -> DecisionCache:
        return RedisDecisionCache(redis)


def _create_test_container(
    pg_conn: AsyncConnection,
    ch_conn: Connection,
    redis: Redis,
    settings: Settings,
) -> AsyncContainer:
    return make_async_container(
        _TestInfraProvider(settings, pg_conn, ch_conn, redis),
        PasswordHasherProvider(),
        TokenServiceProvider(),
        UnitOfWorkProvider(),
        ClickHouseGatewayProvider(),
        EventGatewayProvider(),
        AuthUseCaseProvider(),
        UserUseCaseProvider(),
        FeatureFlagUseCaseProvider(),
        MetricUseCaseProvider(),
        GuardrailUseCaseProvider(),
        EventUseCaseProvider(),
        ExperimentUseCaseProvider(),
        ConflictDomainUseCaseProvider(),
        DecisionUseCaseProvider(),
        ReportUseCaseProvider(),
        TargetingRuleParserProvider(),
        UserRepositoryProvider(),
        RefreshTokenRepositoryProvider(),
        ExperimentRepositoryProvider(),
        ExperimentReviewRepositoryProvider(),
        RevisionRepositoryProvider(),
        DecisionRepositoryProvider(),
        EventRepositoryProvider(),
        FeatureFlagRepositoryProvider(),
        GuardrailRepositoryProvider(),
        MetricRepositoryProvider(),
        ConflictDomainRepositoryProvider(),
        UserQueryProvider(),
        ExperimentQueryProvider(),
        FeatureFlagQueryProvider(),
        EventQueryProvider(),
        DecisionQueryProvider(),
        MetricQueryProvider(),
        GuardrailQueryProvider(),
        ConflictDomainQueryProvider(),
        ReportQueryProvider(),
        NotificationSendersProvider(),
        NotificationRepositoryProvider(),
        NotificationUseCaseProvider(),
        NotificationQueryProvider(),
        NotificationDispatcherProvider(),
    )


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    import os

    os.environ.setdefault("JWT_SECRET", TEST_JWT_SECRET)
    return Settings()


@pytest.fixture(scope="session")
async def test_engine(test_settings: Settings) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(
        test_settings.database_url.get_secret_value(),
        echo=False,
        poolclass=NullPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def _ch_tables(test_settings: Settings) -> AsyncIterator[Connection]:
    from asynch import Connection as AsynchConnection
    from clickhouse_migrations.clickhouse_cluster import ClickhouseCluster

    db_name = f"test_{uuid.uuid4().hex}"

    cluster = ClickhouseCluster(
        db_host=test_settings.CLICKHOUSE_HOST,
        db_port=str(test_settings.CLICKHOUSE_PORT),
        db_user=test_settings.CLICKHOUSE_USER,
        db_password=test_settings.CLICKHOUSE_PASSWORD.get_secret_value(),
    )
    cluster.migrate(
        db_name=db_name,
        migration_path=str(MIGRATIONS_PATH),
        create_db_if_no_exists=True,
    )

    async with AsynchConnection(
        host=test_settings.CLICKHOUSE_HOST,
        port=test_settings.CLICKHOUSE_PORT,
        user=test_settings.CLICKHOUSE_USER,
        password=test_settings.CLICKHOUSE_PASSWORD.get_secret_value(),
        database=db_name,
    ) as conn:
        yield conn

    with cluster.connection("") as sync_conn:
        sync_conn.execute(f'DROP DATABASE IF EXISTS "{db_name}"')


@pytest_asyncio.fixture
async def ch_connection(test_settings: Settings, _ch_tables: None) -> AsyncIterator[Connection]:
    conn = Connection(
        host=test_settings.CLICKHOUSE_HOST,
        port=test_settings.CLICKHOUSE_PORT,
        user=test_settings.CLICKHOUSE_USER,
        password=test_settings.CLICKHOUSE_PASSWORD.get_secret_value(),
        database=test_settings.CLICKHOUSE_DB,
        client_settings={"async_insert": "1"},
    )
    await conn.connect()
    yield conn


@pytest_asyncio.fixture
async def redis_conn(test_settings: Settings) -> AsyncIterator[Redis]:
    redis = Redis(
        host=test_settings.REDIS_HOST,
        port=test_settings.REDIS_PORT,
        decode_responses=True,
    )
    yield redis
    await redis.aclose()


@pytest_asyncio.fixture
async def test_conn(test_engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    async with test_engine.connect() as conn:
        trans = await conn.begin()
        yield conn
        await trans.rollback()


@pytest_asyncio.fixture
async def uow(test_conn: AsyncConnection) -> AsyncIterator[SqlAlchemyUnitOfWork]:
    session_maker = async_sessionmaker(
        bind=test_conn,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
        class_=AsyncSession,
    )
    yield SqlAlchemyUnitOfWork(session_maker)


@pytest_asyncio.fixture
async def test_container(
    test_conn: AsyncConnection,
    ch_connection: Connection,
    redis_conn: Redis,
    test_settings: Settings,
) -> AsyncIterator[AsyncContainer]:
    container = _create_test_container(test_conn, ch_connection, redis_conn, test_settings)
    yield container
    await container.close()


@pytest_asyncio.fixture
async def test_app(
    test_container: AsyncContainer,
    test_settings: Settings,
) -> AsyncIterator[Any]:
    app = create_app(app_settings=test_settings, app_lifespan=lifespan)
    setup_dishka(container=test_container, app=app)
    async with LifespanManager(app=app) as ac:
        yield ac.app


@pytest_asyncio.fixture
async def client(test_app: Any) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://test/api/v1",
    ) as ac:
        yield ac


async def create_test_user(
    uow: SqlAlchemyUnitOfWork,
    *,
    username: str = "testuser",
    email: str = "testuser@example.com",
    password: str = "SecurePass1!",
    full_name: str = "Test User",
    roles: tuple[str, ...] = ("admin", "experimenter", "approver"),
    is_active: bool = True,
) -> dict[str, Any]:
    tag = uuid.uuid4().hex[:12]
    real_username = f"{username}_{tag}"
    real_email = f"{tag}_{email}"
    hashed = Argon2PasswordHasher().hash(password)

    async with uow as u:
        user = UserModel(
            username=real_username,
            email=real_email,
            full_name=full_name,
            password_hash=hashed.value,
            is_active=is_active,
        )
        u.session.add(user)
        await u.flush()
        for r in roles:
            u.session.add(UserRoleModel(user_id=user.id, role=r))
        await u.commit()

    return {
        "id": user.id,
        "username": real_username,
        "email": real_email,
        "password": password,
        "full_name": full_name,
        "roles": list(roles),
    }


async def _login(client: AsyncClient, username: str, password: str) -> dict[str, Any]:
    resp = await client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()


@pytest_asyncio.fixture
async def admin_user(uow: SqlAlchemyUnitOfWork) -> dict[str, Any]:
    return await create_test_user(uow, username="admin", email="admin@test.com")


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient, admin_user: dict[str, Any]) -> dict[str, str]:
    data = await _login(client, admin_user["username"], admin_user["password"])
    return {"Authorization": f"Bearer {data['accessToken']}"}


@pytest_asyncio.fixture
async def viewer_user(uow: SqlAlchemyUnitOfWork) -> dict[str, Any]:
    return await create_test_user(uow, username="viewer", email="viewer@test.com", roles=("viewer",))


@pytest_asyncio.fixture
async def viewer_headers(client: AsyncClient, viewer_user: dict[str, Any]) -> dict[str, str]:
    data = await _login(client, viewer_user["username"], viewer_user["password"])
    return {"Authorization": f"Bearer {data['accessToken']}"}
