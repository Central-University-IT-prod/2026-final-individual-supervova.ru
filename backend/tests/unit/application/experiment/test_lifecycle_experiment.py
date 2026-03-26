from unittest.mock import AsyncMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.archive_experiment.dto import ArchiveExperimentInput
from src.application.commands.experiment.archive_experiment.handler import ArchiveExperimentUsecase
from src.application.commands.experiment.pause_experiment.dto import PauseExperimentInput
from src.application.commands.experiment.pause_experiment.handler import PauseExperimentUsecase
from src.application.commands.experiment.reopen_experiment.dto import ReopenExperimentInput
from src.application.commands.experiment.reopen_experiment.handler import ReopenExperimentUsecase
from src.application.commands.experiment.resume_experiment.dto import ResumeExperimentInput
from src.application.commands.experiment.resume_experiment.handler import ResumeExperimentUsecase
from src.application.commands.experiment.start_experiment.dto import StartExperimentInput
from src.application.commands.experiment.start_experiment.handler import StartExperimentUsecase
from src.application.commands.experiment.submit_for_review.dto import SubmitForReviewInput
from src.application.commands.experiment.submit_for_review.handler import SubmitForReviewUsecase
from src.domain.experiment.exceptions import (
    ExperimentAlreadyExistsForFlagError,
    ExperimentNotFoundError,
    InvalidExperimentTransitionError,
)
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from tests.unit.application.fixtures import (
    make_experiment,
    make_revision,
    make_user_id,
    mock_uow_with_experiments,
)

pytestmark = pytest.mark.asyncio


class TestSubmitForReview:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.DRAFT)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())

        await usecase.execute(make_user_id(), SubmitForReviewInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.IN_REVIEW

    async def test_wrong_status_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())

        with pytest.raises(InvalidExperimentTransitionError):
            await usecase.execute(make_user_id(), SubmitForReviewInput(experiment_id=experiment.id.value))

    async def test_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = None
        usecase = SubmitForReviewUsecase(uow=uow, dispatcher=AsyncMock())

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), SubmitForReviewInput(experiment_id=uuid7()))


class TestStartExperiment:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.APPROVED)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.experiment_revisions.get_active_status_by_feature_flag_id = AsyncMock(return_value=None)
        usecase = StartExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        await usecase.execute(make_user_id(), StartExperimentInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.RUNNING

    async def test_conflict_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.APPROVED)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.experiment_revisions.get_current_status_by_feature_flag_id = AsyncMock(
            return_value=ExperimentStatus.DRAFT,
        )
        uow.experiment_revisions.get_active_status_by_feature_flag_id = AsyncMock(
            return_value=ExperimentStatus.RUNNING,
        )
        usecase = StartExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        with pytest.raises(ExperimentAlreadyExistsForFlagError):
            await usecase.execute(make_user_id(), StartExperimentInput(experiment_id=experiment.id.value))


class TestPauseExperiment:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = PauseExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        await usecase.execute(make_user_id(), PauseExperimentInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.PAUSED

    async def test_wrong_status_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.DRAFT)
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = PauseExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        with pytest.raises(InvalidExperimentTransitionError):
            await usecase.execute(make_user_id(), PauseExperimentInput(experiment_id=experiment.id.value))


class TestResumeExperiment:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.PAUSED)
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = ResumeExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        await usecase.execute(make_user_id(), ResumeExperimentInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.RUNNING


class TestArchiveExperiment:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.COMPLETED)
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = ArchiveExperimentUsecase(uow=uow, dispatcher=AsyncMock())

        await usecase.execute(make_user_id(), ArchiveExperimentInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.ARCHIVED


class TestRollbackToControl:
    async def test_rollback_sets_is_rolling_back(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)

        revision.rollback_to_control()

        assert revision.is_rolling_back is True
        assert revision.status == ExperimentStatus.RUNNING

    async def test_rollback_from_non_running_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.PAUSED)

        with pytest.raises(InvalidExperimentTransitionError):
            revision.rollback_to_control()

    async def test_resume_clears_rolling_back(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.PAUSED)
        revision.is_rolling_back = True

        revision.resume()

        assert revision.status == ExperimentStatus.RUNNING
        assert revision.is_rolling_back is False


class TestReopenExperiment:
    async def test_success(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.REJECTED)
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = ReopenExperimentUsecase(uow=uow)

        await usecase.execute(make_user_id(), ReopenExperimentInput(experiment_id=experiment.id.value))

        assert revision.status == ExperimentStatus.DRAFT

    async def test_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = None
        usecase = ReopenExperimentUsecase(uow=uow)

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), ReopenExperimentInput(experiment_id=uuid7()))
