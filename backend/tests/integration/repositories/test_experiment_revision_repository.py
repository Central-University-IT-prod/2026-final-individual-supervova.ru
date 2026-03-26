from decimal import Decimal

import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects import ExperimentId, ExperimentStatus, RevisionId, Variant
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.experiment import SqlAlchemyExperimentRepository
from src.infrastructure.persistence.postgres.repositories.experiment_revision import SqlAlchemyRevisionRepository
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyRevisionRepository:
    async def _save_experiment(self, session: AsyncSession) -> ExperimentId:
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="revowner",
            email="rev@example.com",
            full_name="Revision Owner",
            hashed_password=HashedString("hash"),
            roles={UserRole.EXPERIMENTER, UserRole.VIEWER},
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(user)
        await session.flush()

        flag_id = FeatureFlagId(uuid7())
        flag = FeatureFlag(
            id=flag_id,
            key="rev_flag",
            value_type=FlagValueType.STRING,
            default_value="off",
            owner_id=user_id,
        )
        flag_repo = SqlAlchemyFeatureFlagRepository(session)
        await flag_repo.save(flag)
        await session.flush()

        experiment_id = ExperimentId(uuid7())
        experiment = Experiment(
            id=experiment_id,
            feature_flag_id=flag_id,
            owner_id=user_id,
        )
        exp_repo = SqlAlchemyExperimentRepository(session)
        await exp_repo.save(experiment)
        await session.flush()

        return experiment_id

    async def test_save_and_get_current_by_experiment_id(self, test_session: AsyncSession) -> None:
        experiment_id = await self._save_experiment(test_session)

        repo = SqlAlchemyRevisionRepository(test_session)
        revision = ExperimentRevision(
            id=RevisionId(uuid7()),
            experiment_id=experiment_id,
            name="Revision Alpha",
            config_version=1,
            status=ExperimentStatus.DRAFT,
            audience_share=Decimal("1.0"),
            variants=[
                Variant(name="control", value="off", weight=Decimal("0.5"), is_control=True),
                Variant(name="treatment", value="on", weight=Decimal("0.5"), is_control=False),
            ],
            description="First revision",
        )

        await repo.save(revision)
        await test_session.flush()

        found = await repo.get_current_revision_by_experiment_id(experiment_id)

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.name == "Revision Alpha"
        assert found.config_version == 1
        assert found.status == ExperimentStatus.DRAFT
        assert len(found.variants) == 2

    async def test_get_current_returns_latest_version(self, test_session: AsyncSession) -> None:
        experiment_id = await self._save_experiment(test_session)

        repo = SqlAlchemyRevisionRepository(test_session)

        revision_v1 = ExperimentRevision(
            id=RevisionId(uuid7()),
            experiment_id=experiment_id,
            name="Version One",
            config_version=1,
            status=ExperimentStatus.DRAFT,
            audience_share=Decimal("1.0"),
            variants=[
                Variant(name="control", value="off", weight=Decimal("1.0"), is_control=True),
            ],
        )
        await repo.save(revision_v1)
        await test_session.flush()

        revision_v2 = ExperimentRevision(
            id=RevisionId(uuid7()),
            experiment_id=experiment_id,
            name="Version Two",
            config_version=2,
            status=ExperimentStatus.DRAFT,
            audience_share=Decimal("1.0"),
            variants=[
                Variant(name="control", value="off", weight=Decimal("1.0"), is_control=True),
            ],
        )
        await repo.save(revision_v2)
        await test_session.flush()

        found = await repo.get_current_revision_by_experiment_id(experiment_id)

        assert found is not None
        assert found.name == "Version Two"
        assert found.config_version == 2

    async def test_get_current_by_experiment_id_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyRevisionRepository(test_session)

        found = await repo.get_current_revision_by_experiment_id(ExperimentId(uuid7()))

        assert found is None
