from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.complete_experiment.dto import CompleteExperimentInput
from src.application.commands.experiment.complete_experiment.handler import CompleteExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.completion_reason import CompletionReason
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


class TestCompleteExperiment:
    async def test_completes_with_winner(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="complete_winner_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow, flag_id=flag.id, owner_id=admin_id, status=ExperimentStatus.RUNNING
        )

        usecase = CompleteExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = CompleteExperimentInput(
            experiment_id=experiment.id,
            reason=CompletionReason.ROLLOUT_WINNER,
            comment="Treatment won",
            winner_variant_name="treatment",
        )

        await usecase.execute(UserId(admin_id), dto)

        from sqlalchemy import select

        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel).where(ExperimentRevisionModel.experiment_id == experiment.id)
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.COMPLETED

    async def test_completes_without_winner(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="complete_no_winner_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow, flag_id=flag.id, owner_id=admin_id, status=ExperimentStatus.RUNNING
        )

        usecase = CompleteExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = CompleteExperimentInput(
            experiment_id=experiment.id,
            reason=CompletionReason.NO_EFFECT,
            comment="No significant effect observed",
        )

        await usecase.execute(UserId(admin_id), dto)

    async def test_nonexistent_experiment_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CompleteExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = CompleteExperimentInput(
            experiment_id=uuid7(),
            reason=CompletionReason.ROLLBACK,
            comment="Rolled back",
        )

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_complete(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="viewer_complete_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow, flag_id=flag.id, owner_id=admin_id, status=ExperimentStatus.RUNNING
        )

        usecase = CompleteExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = CompleteExperimentInput(
            experiment_id=experiment.id,
            reason=CompletionReason.ROLLBACK,
            comment="Rolled back",
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
