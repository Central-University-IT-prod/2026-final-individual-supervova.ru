from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.review_experiment.dto import ReviewExperimentInput
from src.application.commands.experiment.review_experiment.handler import ReviewExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import (
    seed_admin,
    seed_experiment_with_revision,
    seed_experimenter_with_approver,
    seed_feature_flag,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestReviewExperiment:
    async def test_approval_reaches_min_approves_and_moves_to_approved(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, approver_id = await seed_experimenter_with_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="approve_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow,
            flag_id=flag.id,
            owner_id=experimenter_id,
            status=ExperimentStatus.IN_REVIEW,
        )

        usecase = ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = ReviewExperimentInput(
            experiment_id=experiment.id,
            action=ReviewAction.APPROVED,
            comment="Looks good",
        )

        await usecase.execute(UserId(approver_id), dto)

        from sqlalchemy import select

        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel).where(ExperimentRevisionModel.experiment_id == experiment.id)
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.APPROVED

    async def test_request_changes_moves_to_draft(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, approver_id = await seed_experimenter_with_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="request_changes_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow,
            flag_id=flag.id,
            owner_id=experimenter_id,
            status=ExperimentStatus.IN_REVIEW,
        )

        usecase = ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = ReviewExperimentInput(
            experiment_id=experiment.id,
            action=ReviewAction.REQUEST_CHANGES,
            comment="Please fix variants",
        )

        await usecase.execute(UserId(approver_id), dto)

        from sqlalchemy import select

        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel)
                .where(ExperimentRevisionModel.experiment_id == experiment.id)
                .order_by(ExperimentRevisionModel.config_version.desc())
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.DRAFT

    async def test_rejection_moves_to_rejected(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id, approver_id = await seed_experimenter_with_approver(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="reject_flag")
        experiment, _ = await seed_experiment_with_revision(
            uow,
            flag_id=flag.id,
            owner_id=experimenter_id,
            status=ExperimentStatus.IN_REVIEW,
        )

        usecase = ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = ReviewExperimentInput(
            experiment_id=experiment.id,
            action=ReviewAction.REJECTED,
            comment="Not suitable",
        )

        await usecase.execute(UserId(approver_id), dto)

        from sqlalchemy import select

        from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

        async with uow as u:
            revision = await u.session.scalar(
                select(ExperimentRevisionModel).where(ExperimentRevisionModel.experiment_id == experiment.id)
            )
            assert revision is not None
            assert revision.status == ExperimentStatus.REJECTED

    async def test_nonexistent_experiment_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        _, approver_id = await seed_experimenter_with_approver(uow)

        usecase = ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = ReviewExperimentInput(
            experiment_id=uuid7(),
            action=ReviewAction.APPROVED,
        )

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(approver_id), dto)
