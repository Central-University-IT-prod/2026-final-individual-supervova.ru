from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.complete_experiment.dto import CompleteExperimentInput
from src.application.commands.experiment.complete_experiment.handler import CompleteExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError, InvalidExperimentDataError
from src.domain.experiment.value_objects.experiment.completion_reason import CompletionReason
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.experiment.variant import Variant
from tests.unit.application.fixtures import (
    make_experiment,
    make_revision,
    make_user_id,
    mock_uow_with_experiments,
)

pytestmark = pytest.mark.asyncio


def _make_usecase(uow: MagicMock | None = None) -> CompleteExperimentUsecase:
    return CompleteExperimentUsecase(uow=uow or mock_uow_with_experiments(), dispatcher=AsyncMock())


class TestCompleteExperimentSuccess:
    async def test_no_effect(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = CompleteExperimentInput(
            experiment_id=experiment.id.value,
            reason=CompletionReason.NO_EFFECT,
            comment="No significant difference",
        )

        await usecase.execute(make_user_id(), dto)

        assert revision.status == ExperimentStatus.COMPLETED
        assert experiment.completion_decision is not None
        uow.experiment_revisions.save.assert_awaited_once()
        uow.experiments.save.assert_awaited_once()

    async def test_rollout_winner_with_variant(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        variants = [
            Variant(name="control", value="off", weight=Decimal("0.5"), is_control=True),
            Variant(name="treatment", value="on", weight=Decimal("0.5"), is_control=False),
        ]
        revision = make_revision(
            experiment_id=experiment.id,
            status=ExperimentStatus.RUNNING,
            audience_share=Decimal("1.0"),
            variants=variants,
        )
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = CompleteExperimentInput(
            experiment_id=experiment.id.value,
            reason=CompletionReason.ROLLOUT_WINNER,
            comment="Treatment wins",
            winner_variant_name="treatment",
        )

        await usecase.execute(make_user_id(), dto)

        assert revision.status == ExperimentStatus.COMPLETED
        assert experiment.completion_decision is not None
        assert experiment.completion_decision.winner_variant is not None
        assert experiment.completion_decision.winner_variant.name == "treatment"


class TestCompleteExperimentFailures:
    async def test_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = None
        usecase = _make_usecase(uow=uow)
        dto = CompleteExperimentInput(
            experiment_id=uuid7(),
            reason=CompletionReason.NO_EFFECT,
            comment="x",
        )

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(make_user_id(), dto)

    async def test_rollout_winner_without_variant_name_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = CompleteExperimentInput(
            experiment_id=experiment.id.value,
            reason=CompletionReason.ROLLOUT_WINNER,
            comment="x",
            winner_variant_name=None,
        )

        with pytest.raises(InvalidExperimentDataError):
            await usecase.execute(make_user_id(), dto)

    async def test_rollout_winner_unknown_variant_raises(self) -> None:
        experiment = make_experiment()
        assert experiment.id is not None
        revision = make_revision(experiment_id=experiment.id, status=ExperimentStatus.RUNNING)
        uow = mock_uow_with_experiments()
        uow.experiments.get_by_id.return_value = experiment
        uow.experiment_revisions.get_current_revision_by_experiment_id.return_value = revision
        usecase = _make_usecase(uow=uow)
        dto = CompleteExperimentInput(
            experiment_id=experiment.id.value,
            reason=CompletionReason.ROLLOUT_WINNER,
            comment="x",
            winner_variant_name="nonexistent",
        )

        with pytest.raises(InvalidExperimentDataError):
            await usecase.execute(make_user_id(), dto)
