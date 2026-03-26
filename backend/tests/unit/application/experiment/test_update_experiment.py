from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.update_experiment.dto import UpdateExperimentInput
from src.application.commands.experiment.update_experiment.handler import UpdateExperimentUsecase
from src.domain.common.exceptions import IsArchivedError
from src.domain.experiment.exceptions import (
    ExperimentNotFoundError,
    InvalidExperimentDataError,
    InvalidExperimentTransitionError,
)
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from tests.unit.application.fixtures import (
    make_experiment,
    make_revision,
    make_user_id,
    mock_feature_flag_on_uow,
    mock_uow_with_experiments,
)

pytestmark = pytest.mark.asyncio


def _make_usecase(
    uow: MagicMock | None = None,
) -> UpdateExperimentUsecase:
    if uow is None:
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
    return UpdateExperimentUsecase(uow=uow)


class TestUpdateExperimentSuccess:
    async def test_rename_returns_rich_output(self) -> None:
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id, name="Old Name")
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value, name="New Name")

        result = await usecase.execute(make_user_id(), dto)

        assert revision.name == "New Name"
        assert result.name == "New Name"
        assert result.experiment_id == experiment.id.value  # type: ignore[union-attr]
        assert result.revision_id == revision.id.value  # type: ignore[union-attr]
        assert result.status == ExperimentStatus.DRAFT
        assert result.reviews == []
        uow.experiment_revisions.save.assert_awaited_once()

    async def test_unset_fields_are_not_modified(self) -> None:
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id, name="Original")
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value)

        result = await usecase.execute(make_user_id(), dto)

        assert result.name == "Original"
        assert result.description is None

    async def test_calls_guardrail_validation(self) -> None:
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id)
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.guardrails.ensure_active = AsyncMock(return_value=None)
        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value, guardrail_ids=[uuid4()])

        await usecase.execute(make_user_id(), dto)

        uow.guardrails.ensure_active.assert_awaited_once()


class TestUpdateExperimentFailures:
    async def test_experiment_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = None
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=uuid7())

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), dto)

    async def test_revision_not_found_raises(self) -> None:
        experiment = make_experiment()
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = None
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=uuid7())

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), dto)

    async def test_name_too_short_raises(self) -> None:
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id, name="OK Name")
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value, name="AB")

        with pytest.raises(InvalidExperimentDataError):
            await usecase.execute(make_user_id(), dto)

    async def test_not_draft_raises(self) -> None:
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value, name="New Name")

        with pytest.raises(InvalidExperimentTransitionError):
            await usecase.execute(make_user_id(), dto)

    async def test_archived_guardrail_raises_with_values(self) -> None:
        guardrail_id = uuid4()
        experiment = make_experiment()
        revision = make_revision(experiment_id=experiment.id)
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        uow.guardrails.ensure_active = AsyncMock(
            side_effect=IsArchivedError("Guardrails are archived", archived_values=[guardrail_id]),
        )
        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(experiment_id=revision.experiment_id.value, guardrail_ids=[guardrail_id])

        with pytest.raises(IsArchivedError) as exc_info:
            await usecase.execute(make_user_id(), dto)

        assert guardrail_id in exc_info.value.archived_values
        uow.commit.assert_not_called()
