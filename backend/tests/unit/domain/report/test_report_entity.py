from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from uuid6 import uuid7

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.report.entities import Report
from src.domain.report.exceptions import InvalidReportDataError
from src.domain.report.value_objects.conflict_policy_stats import ConflictPolicyStats
from src.domain.report.value_objects.conflict_stats import ConflictStats
from src.domain.report.value_objects.report_observation_window import ReportObservationWindow


class TestReportObservationWindow:
    def test_valid_window(self) -> None:
        now = datetime.now(UTC)
        window = ReportObservationWindow(from_=now - timedelta(days=7), to=now - timedelta(seconds=1))
        assert window.from_ < window.to

    def test_from_after_to_raises(self) -> None:
        now = datetime.now(UTC)
        with pytest.raises(InvalidReportDataError, match="before"):
            ReportObservationWindow(from_=now, to=now - timedelta(days=1))

    def test_equal_from_to_raises(self) -> None:
        now = datetime.now(UTC)
        with pytest.raises(InvalidReportDataError, match="before"):
            ReportObservationWindow(from_=now, to=now)


class TestReportEntity:
    def test_future_observation_window_raises(self) -> None:
        now = datetime.now(UTC)
        future = now + timedelta(days=1)
        window = ReportObservationWindow(from_=now - timedelta(days=7), to=future)
        with pytest.raises(InvalidReportDataError, match="future"):
            Report(
                id=None,
                experiment_id=ExperimentId(uuid7()),
                observation_window=window,
            )

    def test_valid_report_creation(self) -> None:
        now = datetime.now(UTC)
        window = ReportObservationWindow(
            from_=now - timedelta(days=7),
            to=now - timedelta(seconds=1),
        )
        report = Report(
            id=None,
            experiment_id=ExperimentId(uuid7()),
            observation_window=window,
        )
        assert report.metric_results == []
        assert report.conflict_stats is None
        assert report.guardrail_triggers == []


class TestConflictStats:
    def test_empty_per_policy_gives_zero_win_rate(self) -> None:
        stats = ConflictStats(per_policy=())
        assert stats.win_rate == Decimal(0)
        assert stats.total_wins == 0
        assert stats.total_losses == 0

    def test_single_policy_stats(self) -> None:
        policy_stats = ConflictPolicyStats(
            conflict_type=ConflictPolicy.MUTUAL_EXCLUSION,
            win_count=3,
            lose_count=1,
        )
        stats = ConflictStats(per_policy=(policy_stats,))
        assert stats.total_wins == 3
        assert stats.total_losses == 1
        assert stats.win_rate == Decimal(3) / Decimal(4)

    def test_multiple_policies(self) -> None:
        mutual = ConflictPolicyStats(
            conflict_type=ConflictPolicy.MUTUAL_EXCLUSION,
            win_count=2,
            lose_count=3,
        )
        bid = ConflictPolicyStats(
            conflict_type=ConflictPolicy.BID_BASED,
            win_count=5,
            lose_count=0,
        )
        stats = ConflictStats(per_policy=(mutual, bid))
        assert stats.total_wins == 7
        assert stats.total_losses == 3
        assert stats.win_rate == Decimal(7) / Decimal(10)


class TestConflictPolicyStats:
    def test_win_rate_all_wins(self) -> None:
        ps = ConflictPolicyStats(
            conflict_type=ConflictPolicy.BID_BASED,
            win_count=10,
            lose_count=0,
        )
        assert ps.win_rate == Decimal(1)

    def test_win_rate_all_losses(self) -> None:
        ps = ConflictPolicyStats(
            conflict_type=ConflictPolicy.BID_BASED,
            win_count=0,
            lose_count=10,
        )
        assert ps.win_rate == Decimal(0)

    def test_win_rate_no_data(self) -> None:
        ps = ConflictPolicyStats(
            conflict_type=ConflictPolicy.PRIORITY_TIERS,
            win_count=0,
            lose_count=0,
        )
        assert ps.win_rate == Decimal(0)
