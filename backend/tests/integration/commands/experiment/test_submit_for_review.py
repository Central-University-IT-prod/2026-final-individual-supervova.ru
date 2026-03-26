from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.submit_for_review.dto import SubmitForReviewInput
from src.application.commands.experiment.submit_for_review.handler import SubmitForReviewUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import (
    seed_admin,
    seed_approver,
    seed_experiment_with_revision,
    seed_experimenter_with_approver,
    seed_feature_flag,
    seed_viewer,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestSubmitForReview:
    async def test_owner_submits_for_review(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, _ = await seed_experimenter_with_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="submit_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=experimenter_id)

        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())
        dto = SubmitForReviewInput(experiment_id=experiment.id)

        await usecase.execute(UserId(experimenter_id), dto)

        from sqlalchemy import select

        from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel).where(ExperimentRevisionModel.experiment_id == experiment.id)
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.IN_REVIEW

    async def test_admin_submits_for_non_owned_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, _ = await seed_experimenter_with_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="admin_submit_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=experimenter_id)

        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())
        dto = SubmitForReviewInput(experiment_id=experiment.id)

        await usecase.execute(UserId(admin_id), dto)

    async def test_non_owner_non_admin_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, _ = await seed_experimenter_with_approver(uow)
        approver_id = await seed_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="non_owner_submit_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=experimenter_id)

        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())
        dto = SubmitForReviewInput(experiment_id=experiment.id)

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(approver_id), dto)

    async def test_nonexistent_experiment_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())
        dto = SubmitForReviewInput(experiment_id=uuid7())

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_submit(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)

        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())
        dto = SubmitForReviewInput(experiment_id=uuid7())

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
