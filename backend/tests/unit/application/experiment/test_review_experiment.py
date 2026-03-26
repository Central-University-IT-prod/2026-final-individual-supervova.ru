from unittest.mock import AsyncMock, MagicMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.review_experiment.dto import ReviewExperimentInput
from src.application.commands.experiment.review_experiment.handler import ReviewExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.domain.user.exceptions import UserIsNotApproverError
from tests.unit.application.fixtures import (
    make_experiment,
    make_revision,
    make_user_id,
    mock_uow_with_experiments,
)

pytestmark = pytest.mark.asyncio


def _make_usecase(
    uow: MagicMock | None = None,
    *,
    min_approvals: int = 1,
) -> ReviewExperimentUsecase:
    if uow is None:
        uow = mock_uow_with_experiments()
    uow.users.ensure_approver = AsyncMock(return_value=min_approvals)
    return ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())


class TestReviewExperimentApprove:
    async def test_approve_saves_review_and_sets_approved(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.IN_REVIEW)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.experiment_reviews.count_approvals_for_revision.return_value = 1
        usecase = _make_usecase(uow=uow, min_approvals=1)
        dto = ReviewExperimentInput(experiment_id=experiment.id.value, action=ReviewAction.APPROVED)

        await usecase.execute(make_user_id(), dto)

        uow.experiment_reviews.save.assert_awaited_once()
        assert revision.status == ExperimentStatus.APPROVED

    async def test_approve_below_min_does_not_change_status(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.IN_REVIEW)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.experiment_reviews.count_approvals_for_revision.return_value = 0
        usecase = _make_usecase(uow=uow, min_approvals=2)
        dto = ReviewExperimentInput(experiment_id=experiment.id.value, action=ReviewAction.APPROVED)

        await usecase.execute(make_user_id(), dto)

        uow.experiment_reviews.save.assert_awaited_once()
        assert revision.status == ExperimentStatus.IN_REVIEW


class TestReviewExperimentOtherActions:
    async def test_request_changes_reverts_to_draft(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.IN_REVIEW)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = ReviewExperimentInput(experiment_id=experiment.id.value, action=ReviewAction.REQUEST_CHANGES)

        await usecase.execute(make_user_id(), dto)

        assert revision.status == ExperimentStatus.DRAFT

    async def test_reject_changes_status(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.IN_REVIEW)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = ReviewExperimentInput(experiment_id=experiment.id.value, action=ReviewAction.REJECTED)

        await usecase.execute(make_user_id(), dto)

        assert revision.status == ExperimentStatus.REJECTED


class TestReviewExperimentFailures:
    async def test_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = None
        usecase = _make_usecase(uow=uow)
        dto = ReviewExperimentInput(experiment_id=uuid7(), action=ReviewAction.APPROVED)

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), dto)

    async def test_not_approver_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.IN_REVIEW)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.users.ensure_approver = AsyncMock(side_effect=UserIsNotApproverError("not approver"))
        usecase = ReviewExperimentUsecase(uow=uow, dispatcher=AsyncMock())
        dto = ReviewExperimentInput(experiment_id=experiment.id.value, action=ReviewAction.APPROVED)

        with pytest.raises(UserIsNotApproverError):
            await usecase.execute(make_user_id(), dto)
