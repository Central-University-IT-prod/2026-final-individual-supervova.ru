from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.report.generate_report.dto import (
    ConflictPolicyStatsOutput,
    ConflictStatsOutput,
    GenerateReportOutput,
    GuardrailTriggerOutput,
    MetricDynamicsPointOutput,
    MetricResultOutput,
)

if TYPE_CHECKING:
    from src.application.ports.metric_log_writer import MetricLogEntry
    from src.domain.report.entities import Report


def entity_to_output(
    entity: Report,
    metric_dynamics: list[MetricLogEntry],
) -> GenerateReportOutput:
    metric_results = [
        MetricResultOutput(
            metric_id=mr.metric_id.value,
            variant_id=mr.variant_id,
            value=mr.value,
        )
        for mr in entity.metric_results
    ]

    conflict_stats_out: ConflictStatsOutput | None = None
    if entity.conflict_stats:
        conflict_stats_out = ConflictStatsOutput(
            win_rate=entity.conflict_stats.win_rate,
            per_policy=[
                ConflictPolicyStatsOutput(
                    conflict_type=ps.conflict_type.value,
                    win_count=ps.win_count,
                    lose_count=ps.lose_count,
                    win_rate=ps.win_rate,
                )
                for ps in entity.conflict_stats.per_policy
            ],
        )

    triggers = [
        GuardrailTriggerOutput(
            guardrail_id=t.guardrail_id.value if t.guardrail_id else None,
            metric_id=t.metric_id.value,
            threshold=t.threshold,
            observation_window_seconds=int(t.observation_window.total_seconds()),
            action=t.action,
            actual_metric_value=t.actual_metric_value,
            triggered_at=t.triggered_at,
        )
        for t in entity.guardrail_triggers
    ]

    dynamics = [
        MetricDynamicsPointOutput(
            metric_id=e.metric_id,
            variant_id=e.variant_id,
            value=e.value,
            computed_at=e.computed_at,
        )
        for e in metric_dynamics
    ]

    return GenerateReportOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        experiment_id=entity.experiment_id.value,
        from_=entity.observation_window.from_,
        to=entity.observation_window.to,
        metric_results=metric_results,
        conflict_stats=conflict_stats_out,
        guardrail_triggers=triggers,
        metric_dynamics=dynamics,
    )
