from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from decimal import Decimal
    from uuid import UUID

    from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction


@dataclass(frozen=True)
class GenerateReportInput:
    experiment_id: UUID
    from_: datetime
    to: datetime


@dataclass(frozen=True)
class ConflictPolicyStatsOutput:
    conflict_type: str
    win_count: int
    lose_count: int
    win_rate: Decimal


@dataclass(frozen=True)
class ConflictStatsOutput:
    win_rate: Decimal
    per_policy: list[ConflictPolicyStatsOutput]


@dataclass(frozen=True)
class MetricResultOutput:
    metric_id: UUID
    variant_id: UUID | None
    value: Decimal | None


@dataclass(frozen=True)
class GuardrailTriggerOutput:
    guardrail_id: UUID | None
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: GuardrailAction
    actual_metric_value: Decimal
    triggered_at: datetime


@dataclass(frozen=True)
class MetricDynamicsPointOutput:
    metric_id: UUID
    variant_id: UUID | None
    value: Decimal | None
    computed_at: datetime


@dataclass(frozen=True)
class GenerateReportOutput:
    id: UUID
    experiment_id: UUID
    from_: datetime
    to: datetime
    metric_results: list[MetricResultOutput]
    conflict_stats: ConflictStatsOutput | None
    guardrail_triggers: list[GuardrailTriggerOutput]
    metric_dynamics: list[MetricDynamicsPointOutput]
