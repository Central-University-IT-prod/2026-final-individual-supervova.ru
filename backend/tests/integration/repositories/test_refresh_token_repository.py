from datetime import UTC, datetime, timedelta

import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities.refresh_token import RefreshToken
from src.domain.user.entities.user import User
from src.domain.user.value_objects.refresh_token_id import RefreshTokenId
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.refresh_token import SqlAlchemyRefreshTokenRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyRefreshTokenRepository:
    async def _save_user(self, session: AsyncSession) -> UserId:
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="tokenuser",
            email="tokenuser@example.com",
            full_name="Token User",
            hashed_password=HashedString("hash"),
            roles={UserRole.VIEWER},
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(user)
        await session.flush()
        return user_id

    async def test_save_and_get_by_token_hash(self, test_session: AsyncSession) -> None:
        user_id = await self._save_user(test_session)

        repo = SqlAlchemyRefreshTokenRepository(test_session)
        token = RefreshToken(
            id=RefreshTokenId(uuid7()),
            user_id=user_id,
            token_hash="abc123hash",
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )

        await repo.save(token)
        await test_session.flush()

        found = await repo.get_by_token_hash("abc123hash")

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.user_id == user_id
        assert found.token_hash == "abc123hash"
        assert found.is_revoked is False

    async def test_get_by_token_hash_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyRefreshTokenRepository(test_session)

        found = await repo.get_by_token_hash("nonexistent_hash")

        assert found is None
