from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.application.queries.experiment.include import ExperimentInclude
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.models.variant import VariantModel
from src.infrastructure.persistence.postgres.queries.experiment.get_experiment import PostgresGetExperimentQuery
from src.infrastructure.persistence.postgres.queries.experiment.list_experiments import PostgresListExperimentsQuery

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio


async def _create_viewer(session: AsyncSession) -> UserId:
    user_id = uuid7()
    session.add(
        UserModel(
            id=user_id, username=f"viewer_{user_id}", email=f"v_{user_id}@t.com", full_name="V", password_hash="h"
        )
    )
    session.add(UserRoleModel(id=uuid7(), user_id=user_id, role="viewer"))
    await session.flush()
    return UserId(user_id)


async def _setup_experiment(session: AsyncSession) -> tuple:
    owner = UserModel(
        id=uuid7(),
        username=f"exp_owner_{uuid7()}",
        email=f"exp_owner_{uuid7()}@test.com",
        full_name="Experiment Owner",
        password_hash="hash",
    )
    session.add(owner)
    await session.flush()

    flag = FeatureFlagModel(
        id=uuid7(),
        key=f"exp_flag_{uuid7()}",
        value_type=FlagValueType.BOOLEAN,
        default_value=False,
        description="Test flag",
    )
    session.add(flag)
    await session.flush()

    experiment = ExperimentModel(id=uuid7(), feature_flag_id=flag.id, owner_id=owner.id)
    session.add(experiment)
    await session.flush()

    revision = ExperimentRevisionModel(
        id=uuid7(),
        experiment_id=experiment.id,
        name="Test Experiment",
        config_version=1,
        status=ExperimentStatus.DRAFT,
        audience_share=Decimal("0.5"),
        description="A test experiment",
    )
    session.add(revision)
    await session.flush()

    variant = VariantModel(
        id=uuid7(), revision_id=revision.id, name="control", value=False, weight=Decimal("0.5"), is_control=True
    )
    session.add(variant)
    await session.flush()

    return owner, flag, experiment, revision


class TestPostgresGetExperimentQuery:
    async def test_get_by_id(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        _, flag, experiment, _ = await _setup_experiment(test_session)

        query = PostgresGetExperimentQuery(uow)
        result = await query.execute(experiment_id=experiment.id)

        assert result is not None
        assert result.experiment_id == experiment.id
        assert result.flag_key == flag.key
        assert result.owner is None
        assert result.feature_flag is None

    async def test_get_with_feature_flag_include(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        _, flag, experiment, _ = await _setup_experiment(test_session)

        query = PostgresGetExperimentQuery(uow)
        result = await query.execute(experiment_id=experiment.id, include={ExperimentInclude.FEATURE_FLAG})

        assert result is not None
        assert result.feature_flag is not None
        assert result.feature_flag.key == flag.key

    async def test_get_with_owner_include(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        owner, _, experiment, _ = await _setup_experiment(test_session)

        query = PostgresGetExperimentQuery(uow)
        result = await query.execute(experiment_id=experiment.id, include={ExperimentInclude.OWNER})

        assert result is not None
        assert result.owner is not None
        assert result.owner.user_id == owner.id

    async def test_get_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        query = PostgresGetExperimentQuery(uow)
        result = await query.execute(experiment_id=uuid7())

        assert result is None


class TestPostgresListExperimentsQuery:
    async def test_list(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        for _ in range(3):
            await _setup_experiment(test_session)

        query = PostgresListExperimentsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3

    async def test_list_filter_by_status(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        await _setup_experiment(test_session)

        query = PostgresListExperimentsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0, status=ExperimentStatus.DRAFT)

        assert all(item.status == ExperimentStatus.DRAFT for item in result.items)

    async def test_list_with_feature_flag_include(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        await _setup_experiment(test_session)

        query = PostgresListExperimentsQuery(uow)
        result = await query.execute(
            initiator_id=initiator, limit=10, offset=0, include={ExperimentInclude.FEATURE_FLAG}
        )

        assert all(item.feature_flag is not None for item in result.items)
