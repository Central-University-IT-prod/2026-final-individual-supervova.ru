import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyFeatureFlagRepository:
    async def _save_owner(self, session: AsyncSession) -> UserId:
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="flagowner",
            email="flagowner@example.com",
            full_name="Flag Owner",
            hashed_password=HashedString("hash"),
            roles={UserRole.VIEWER},
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(user)
        await session.flush()
        return user_id

    async def test_save_and_get_by_key(self, test_session: AsyncSession) -> None:
        owner_id = await self._save_owner(test_session)

        repo = SqlAlchemyFeatureFlagRepository(test_session)
        flag = FeatureFlag(
            id=FeatureFlagId(uuid7()),
            key="dark_mode",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=owner_id,
            description="Enable dark mode",
            metadata={"env": "prod"},
        )

        await repo.save(flag)
        await test_session.flush()

        found = await repo.get_by_key("dark_mode")

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.key == "dark_mode"
        assert found.value_type == FlagValueType.BOOLEAN
        assert found.description == "Enable dark mode"

    async def test_get_by_key_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyFeatureFlagRepository(test_session)

        found = await repo.get_by_key("nonexistent_flag")

        assert found is None
