from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from uuid6 import uuid7

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.guardrail.value_objects.trigger_record import GuardrailTriggerRecord
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.report.entities import Report
from src.domain.report.value_objects.conflict_policy_stats import ConflictPolicyStats
from src.domain.report.value_objects.conflict_stats import ConflictStats
from src.domain.report.value_objects.metric_result import MetricResult
from src.domain.report.value_objects.report_id import ReportId
from src.domain.report.value_objects.report_observation_window import ReportObservationWindow
from src.infrastructure.persistence.postgres.models.report import ReportModel
from src.infrastructure.persistence.postgres.models.report_conflict_stats import (
    ReportConflictPolicyStatsModel,
)
from src.infrastructure.persistence.postgres.models.report_metric_result import (
    ReportMetricResultModel,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.guardrail_trigger import (
        GuardrailTriggerModel,
    )


def report_model_to_entity(
    model: ReportModel,
    trigger_models: list[GuardrailTriggerModel] | None = None,
) -> Report:
    metric_results = [
        MetricResult(
            metric_id=MetricId(value=mr.metric_id),
            variant_id=mr.variant_id,
            value=mr.value,
        )
        for mr in model.metric_results
    ]

    per_policy = tuple(
        ConflictPolicyStats(
            conflict_type=ConflictPolicy(cs.conflict_type),
            win_count=cs.win_count,
            lose_count=cs.lose_count,
        )
        for cs in model.conflict_policy_stats
    )
    conflict_stats = ConflictStats(per_policy=per_policy) if per_policy else None

    guardrail_triggers: list[GuardrailTriggerRecord] = []
    if trigger_models:
        guardrail_triggers = [
            GuardrailTriggerRecord(
                guardrail_id=GuardrailId(value=t.guardrail_id) if t.guardrail_id else None,
                metric_id=MetricId(value=t.metric_id),
                threshold=t.threshold,
                observation_window=timedelta(seconds=t.observation_window_seconds),
                action=GuardrailAction(t.action),
                actual_metric_value=t.actual_metric_value,
                triggered_at=t.triggered_at,
            )
            for t in trigger_models
        ]

    return Report(
        id=ReportId(value=model.id),
        experiment_id=ExperimentId(value=model.experiment_id),
        observation_window=ReportObservationWindow(
            from_=model.observation_from,
            to=model.observation_to,
        ),
        metric_results=metric_results,
        conflict_stats=conflict_stats,
        guardrail_triggers=guardrail_triggers,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def report_entity_to_model(entity: Report) -> ReportModel:
    report_id = entity.id.value if entity.id else uuid7()

    metric_result_models = [
        ReportMetricResultModel(
            id=uuid7(),
            report_id=report_id,
            metric_id=mr.metric_id.value,
            variant_id=mr.variant_id,
            value=mr.value,
        )
        for mr in entity.metric_results
    ]

    conflict_stats_models: list[ReportConflictPolicyStatsModel] = []
    if entity.conflict_stats:
        conflict_stats_models = [
            ReportConflictPolicyStatsModel(
                id=uuid7(),
                report_id=report_id,
                conflict_type=cs.conflict_type,
                win_count=cs.win_count,
                lose_count=cs.lose_count,
            )
            for cs in entity.conflict_stats.per_policy
        ]

    return ReportModel(
        id=report_id,
        experiment_id=entity.experiment_id.value,
        observation_from=entity.observation_window.from_,
        observation_to=entity.observation_window.to,
        metric_results=metric_result_models,
        conflict_policy_stats=conflict_stats_models,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
