from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from decimal import Decimal
    from typing import Any
    from uuid import UUID

    from src.domain.common.value_objects.allowable_types import AllowableTypes
    from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
    from src.domain.experiment.value_objects.review.review_action import ReviewAction
    from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType


@dataclass(frozen=True)
class ExperimentOwnerOutput:
    user_id: UUID
    username: str
    email: str
    full_name: str


@dataclass(frozen=True)
class ExperimentMetricOutput:
    id: UUID
    key: str
    name: str
    computation_type: str
    aggregation_unit: str
    event_id: UUID
    denominator_event_id: UUID | None
    require_events_ids: tuple[UUID, ...]
    description: str | None
    percentile_value: float | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ExperimentGuardrailOutput:
    id: UUID
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ExperimentConflictDomainOutput:
    conflict_domain_id: UUID
    name: str
    policy: str
    description: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ExperimentFeatureFlagOutput:
    id: UUID
    key: str
    value_type: FlagValueType
    default_value: Any
    description: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class VariantOutput:
    name: str
    value: AllowableTypes
    weight: Decimal
    is_control: bool


@dataclass(frozen=True)
class ReviewOutput:
    review_id: UUID
    action: ReviewAction
    approver_id: UUID
    comment: str | None
    created_at: datetime


@dataclass(frozen=True)
class CompletionDecisionOutput:
    reason: str
    comment: str
    winner_variant_name: str | None


@dataclass(frozen=True)
class GetExperimentOutput:
    experiment_id: UUID
    revision_id: UUID
    flag_key: str
    owner_id: UUID
    name: str
    status: ExperimentStatus
    config_version: int
    audience_share: Decimal
    variants: list[VariantOutput]
    description: str | None
    primary_metric_id: UUID | None
    metric_ids: list[UUID]
    guardrail_ids: list[UUID]
    created_at: datetime
    updated_at: datetime

    owner: ExperimentOwnerOutput | None = None
    metrics: list[ExperimentMetricOutput] | None = None
    guardrails: list[ExperimentGuardrailOutput] | None = None
    conflict_domains: list[ExperimentConflictDomainOutput] | None = None
    feature_flag: ExperimentFeatureFlagOutput | None = None
    completion_decision: CompletionDecisionOutput | None = None
