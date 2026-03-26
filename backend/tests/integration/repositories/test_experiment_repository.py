import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.value_objects import ExperimentId
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.experiment import SqlAlchemyExperimentRepository
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyExperimentRepository:
    async def _save_prerequisites(self, session: AsyncSession) -> tuple[FeatureFlagId, UserId]:
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="expowner",
            email="exp@example.com",
            full_name="Experiment Owner",
            hashed_password=HashedString("hash"),
            roles={UserRole.EXPERIMENTER, UserRole.VIEWER},
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(user)
        await session.flush()

        flag_id = FeatureFlagId(uuid7())
        flag = FeatureFlag(
            id=flag_id,
            key="exp_flag",
            value_type=FlagValueType.STRING,
            default_value="off",
            owner_id=user_id,
        )
        flag_repo = SqlAlchemyFeatureFlagRepository(session)
        await flag_repo.save(flag)
        await session.flush()

        return flag_id, user_id

    async def test_save_and_get_by_id(self, test_session: AsyncSession) -> None:
        flag_id, user_id = await self._save_prerequisites(test_session)

        repo = SqlAlchemyExperimentRepository(test_session)
        experiment_id = ExperimentId(uuid7())
        experiment = Experiment(
            id=experiment_id,
            feature_flag_id=flag_id,
            owner_id=user_id,
            priority=5,
        )

        await repo.save(experiment)
        await test_session.flush()

        found = await repo.get_by_id(experiment_id)

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.feature_flag_id == flag_id
        assert found.owner_id == user_id
        assert found.priority == 5

    async def test_get_by_id_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyExperimentRepository(test_session)

        found = await repo.get_by_id(ExperimentId(uuid7()))

        assert found is None
