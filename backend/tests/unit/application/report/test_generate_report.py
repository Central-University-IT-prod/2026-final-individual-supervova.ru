from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from uuid6 import uuid7

from src.application.commands.report.generate_report.dto import GenerateReportInput
from src.application.commands.report.generate_report.handler import GenerateReportUsecase
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.report.exceptions import InvalidReportDataError
from src.domain.report.value_objects.conflict_policy_stats import ConflictPolicyStats
from src.domain.report.value_objects.conflict_stats import ConflictStats
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures.user_fixtures import mock_uow

pytestmark = pytest.mark.asyncio


def _make_dto(
    experiment_id=None,
    from_=None,
    to=None,
) -> GenerateReportInput:
    now = datetime.now(UTC)
    return GenerateReportInput(
        experiment_id=experiment_id or uuid7(),
        from_=from_ or (now - timedelta(days=7)),
        to=to or (now - timedelta(seconds=1)),
    )


def _make_experiment_mock(experiment_id=None):
    exp = MagicMock()
    exp.id = experiment_id or ExperimentId(uuid7())
    return exp


def _make_revision_mock(metric_ids=None):
    rev = MagicMock()
    rev.metric_ids = metric_ids or []
    return rev


def _build_uow(
    *,
    experiment=None,
    revision=None,
    metrics=None,
):
    uow = mock_uow()
    uow.experiments = MagicMock()
    uow.experiments.get_by_id = AsyncMock(return_value=experiment)
    uow.experiment_revisions = MagicMock()
    uow.experiment_revisions.get_current_revision_by_experiment_id = AsyncMock(
        return_value=revision,
    )
    uow.metrics = MagicMock()
    uow.metrics.get_by_ids = AsyncMock(return_value=metrics or [])
    uow.reports = MagicMock()
    uow.reports.save = AsyncMock()
    uow.reports.get_by_id = AsyncMock(return_value=None)
    return uow


class TestGenerateReportValidation:
    async def test_future_observation_window_raises(self) -> None:
        uow = _build_uow(experiment=_make_experiment_mock())
        metric_computer = MagicMock()
        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=None)
        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        future_dto = GenerateReportInput(
            experiment_id=uuid7(),
            from_=datetime.now(UTC) - timedelta(days=1),
            to=datetime.now(UTC) + timedelta(days=1),
        )
        with pytest.raises(InvalidReportDataError, match="future"):
            await usecase.execute(UserId(uuid7()), future_dto)

    async def test_experiment_not_found_raises(self) -> None:
        uow = _build_uow(experiment=None)
        metric_computer = MagicMock()
        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=None)
        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(uuid7()), _make_dto())


class TestGenerateReportSuccess:
    async def test_report_generated_without_metrics(self) -> None:
        experiment = _make_experiment_mock()
        uow = _build_uow(experiment=experiment, revision=_make_revision_mock())
        metric_computer = MagicMock()
        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=None)
        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        result = await usecase.execute(UserId(uuid7()), _make_dto())

        assert result is not None
        assert result.metric_results == []
        assert result.conflict_stats is None
        uow.reports.save.assert_awaited_once()
        uow.commit.assert_awaited_once()

    async def test_report_with_metrics(self) -> None:
        experiment = _make_experiment_mock()
        metric_id = MetricId(uuid7())
        revision = _make_revision_mock(metric_ids=[metric_id])

        mock_metric = MagicMock()
        mock_metric.id = metric_id

        variant_id = uuid7()
        exp_id_str = str(uuid7())
        computed = {
            exp_id_str: {
                str(variant_id): {metric_id: Decimal("42.5")},
            },
        }

        metric_computer = MagicMock()
        metric_computer.compute_for_period = AsyncMock(return_value=computed)

        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=None)

        uow = _build_uow(
            experiment=experiment,
            revision=revision,
            metrics=[mock_metric],
        )
        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        result = await usecase.execute(UserId(uuid7()), _make_dto())

        assert len(result.metric_results) == 1
        assert result.metric_results[0].value == Decimal("42.5")
        assert result.metric_results[0].variant_id == variant_id


class TestConflictStats:
    async def test_conflict_stats_from_computer(self) -> None:
        experiment_id = ExperimentId(uuid7())
        experiment = _make_experiment_mock(experiment_id=experiment_id)
        uow = _build_uow(
            experiment=experiment,
            revision=_make_revision_mock(),
        )

        expected_stats = ConflictStats(
            per_policy=(
                ConflictPolicyStats(
                    conflict_type=ConflictPolicy.MUTUAL_EXCLUSION,
                    win_count=1,
                    lose_count=1,
                ),
            )
        )

        metric_computer = MagicMock()
        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=expected_stats)

        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        dto = _make_dto(experiment_id=experiment_id.value)
        result = await usecase.execute(UserId(uuid7()), dto)

        conflict_stats_computer.compute_conflict_stats.assert_awaited_once_with(
            experiment_id=experiment_id.value,
            start=dto.from_,
            end=dto.to,
        )

        assert result.conflict_stats is not None
        assert len(result.conflict_stats.per_policy) == 1
        policy_stats = result.conflict_stats.per_policy[0]
        assert policy_stats.conflict_type == ConflictPolicy.MUTUAL_EXCLUSION.value
        assert policy_stats.win_count == 1
        assert policy_stats.lose_count == 1
        assert policy_stats.win_rate == Decimal("0.5")

    async def test_no_conflict_stats_when_no_conflict_decisions(self) -> None:
        experiment_id = ExperimentId(uuid7())
        experiment = _make_experiment_mock(experiment_id=experiment_id)
        uow = _build_uow(
            experiment=experiment,
            revision=_make_revision_mock(),
        )

        metric_computer = MagicMock()
        conflict_stats_computer = MagicMock()
        conflict_stats_computer.compute_conflict_stats = AsyncMock(return_value=None)

        usecase = GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=AsyncMock(),
        )

        dto = _make_dto(experiment_id=experiment_id.value)
        result = await usecase.execute(UserId(uuid7()), dto)

        assert result.conflict_stats is None
