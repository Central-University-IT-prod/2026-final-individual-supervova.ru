from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.start_experiment.dto import StartExperimentInput
from src.application.commands.experiment.start_experiment.handler import StartExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import (
    seed_admin,
    seed_experiment_with_revision,
    seed_feature_flag,
    seed_viewer,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestStartExperiment:
    async def test_starts_approved_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="start_exp_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow, flag_id=flag.id, owner_id=admin_id, status=ExperimentStatus.APPROVED
        )

        usecase = StartExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = StartExperimentInput(experiment_id=experiment.id)

        await usecase.execute(UserId(admin_id), dto)

        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel)
                .where(ExperimentRevisionModel.experiment_id == experiment.id)
                .options(selectinload(ExperimentRevisionModel.variants))
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.RUNNING

    async def test_nonexistent_experiment_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = StartExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = StartExperimentInput(experiment_id=uuid7())

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_start_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="viewer_start_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow, flag_id=flag.id, owner_id=admin_id, status=ExperimentStatus.APPROVED
        )

        usecase = StartExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = StartExperimentInput(experiment_id=experiment.id)

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
