from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.report.exceptions import InvalidReportDataError

if TYPE_CHECKING:
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.guardrail.value_objects.trigger_record import GuardrailTriggerRecord
    from src.domain.report.value_objects.conflict_stats import ConflictStats
    from src.domain.report.value_objects.metric_result import MetricResult
    from src.domain.report.value_objects.report_id import ReportId
    from src.domain.report.value_objects.report_observation_window import ReportObservationWindow


@dataclass
class Report(BaseEntity):
    id: ReportId | None
    experiment_id: ExperimentId
    observation_window: ReportObservationWindow
    metric_results: list[MetricResult] = field(default_factory=list)
    conflict_stats: ConflictStats | None = None
    guardrail_triggers: list[GuardrailTriggerRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        now = datetime.now(UTC)
        if self.observation_window.to > now:
            msg = "Observation window 'to' must not be in the future"
            raise InvalidReportDataError(msg)
