from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.review.review_action import ReviewAction


@dataclass(frozen=True)
class VariantOutput:
    name: str
    value: str | int | float | bool | Decimal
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
    winner_variant_name: str | None = None


@dataclass(frozen=True)
class ExperimentDetailOutput:
    experiment_id: UUID
    revision_id: UUID
    feature_flag_id: UUID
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
    priority: int
    bid: Decimal | None
    completion_decision: CompletionDecisionOutput | None
    reviews: list[ReviewOutput]
    created_at: datetime
    updated_at: datetime
