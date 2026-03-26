from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.experiment.exceptions import (
    InvalidExperimentDataError,
    InvalidExperimentTransitionError,
)
from src.domain.experiment.value_objects import (
    VALID_TRANSITIONS,
    ExperimentStatus,
)
from src.domain.experiment.value_objects import (
    CompletionReason as CompletionReasonEnum,
)

if TYPE_CHECKING:
    from decimal import Decimal

    from src.domain.experiment.value_objects import (
        CompletionDecision,
        ExperimentId,
        RevisionId,
        Variant,
    )
    from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
    from src.domain.metric.value_objects.metric_id import MetricId
    from src.domain.targeting.value_objects.targeting_rule import TargetingRule

EXPERIMENT_NAME_MIN_LENGTH = 3
EXPERIMENT_NAME_MAX_LENGTH = 256


@dataclass
class ExperimentRevision(BaseEntity):
    id: RevisionId | None
    experiment_id: ExperimentId
    name: str
    config_version: int
    status: ExperimentStatus
    audience_share: Decimal
    variants: list[Variant]
    description: str | None = None
    targeting_rule: TargetingRule | None = None
    primary_metric_id: MetricId | None = None
    metric_ids: list[MetricId] = field(default_factory=list)
    guardrail_ids: list[GuardrailId] = field(default_factory=list)
    is_rolling_back: bool = False

    def __post_init__(self) -> None:
        self._validate_name(self.name)
        self._validate_audience_share(self.audience_share)
        self._validate_variants(self.variants)
        self._validate_config_version(self.config_version)
        self._validate_metrics()

    def _validate_name(self, name: str) -> None:
        stripped = name.strip()
        if not EXPERIMENT_NAME_MIN_LENGTH <= len(stripped) <= EXPERIMENT_NAME_MAX_LENGTH:
            msg = (
                f"Experiment name must be between {EXPERIMENT_NAME_MIN_LENGTH} "
                f"and {EXPERIMENT_NAME_MAX_LENGTH} characters long (inclusive)"
            )
            raise InvalidExperimentDataError(msg)
        self.name = stripped

    def _validate_audience_share(self, audience_share: Decimal) -> None:
        if not 0 < audience_share <= 1:
            msg = "Traffic percentage must be between 0 (exclusive) and 1 (inclusive)"
            raise InvalidExperimentDataError(msg)

    def _validate_variants(self, variants: list[Variant]) -> None:
        if not variants:
            msg = "Experiment must have at least one variant"
            raise InvalidExperimentDataError(msg)
        if sum(v.weight for v in variants) != self.audience_share:
            msg = "Sum of variant weights must equal audience share"
            raise InvalidExperimentDataError(msg)
        control_count = sum(1 for v in variants if v.is_control)
        if control_count != 1:
            msg = "Experiment must have exactly one control variant"
            raise InvalidExperimentDataError(msg)

    def _validate_config_version(self, config_version: int) -> None:
        if config_version < 1:
            msg = "Config version must be at least 1"
            raise InvalidExperimentDataError(msg)

    def _validate_metrics(self) -> None:
        if self.primary_metric_id is not None and self.primary_metric_id not in self.metric_ids:
            msg = "Primary metric must be included in experiment metrics"
            raise InvalidExperimentDataError(msg)

    def _status_transition(self, target: ExperimentStatus) -> None:
        allowed = VALID_TRANSITIONS.get(self.status, ())
        if target not in allowed:
            msg = f"Cannot transition from {self.status} to {target}"
            raise InvalidExperimentTransitionError(msg)
        self.status = target
        self.updated_at = datetime.now(UTC)

    def submit_for_review(self) -> None:
        self._status_transition(ExperimentStatus.IN_REVIEW)

    def approve(self) -> None:
        self._status_transition(ExperimentStatus.APPROVED)

    def request_changes(self) -> None:
        self._status_transition(ExperimentStatus.DRAFT)
        self._create_new_version()

    def reject(self) -> None:
        self._status_transition(ExperimentStatus.REJECTED)

    def reopen(self) -> None:
        self._status_transition(ExperimentStatus.DRAFT)
        self._create_new_version()

    def _create_new_version(self) -> None:
        self.id = None
        self.bump_config_version()

    def start(self) -> None:
        self._status_transition(ExperimentStatus.RUNNING)

    def pause(self) -> None:
        self._status_transition(ExperimentStatus.PAUSED)

    def rollback_to_control(self) -> None:
        if self.status != ExperimentStatus.RUNNING:
            msg = "Can only rollback a running experiment"
            raise InvalidExperimentTransitionError(msg)
        self.is_rolling_back = True
        self._touch()

    def resume(self) -> None:
        self._status_transition(ExperimentStatus.RUNNING)
        self.is_rolling_back = False

    def validate_completion_decision(self, decision: CompletionDecision) -> None:
        if decision.reason == CompletionReasonEnum.ROLLOUT_WINNER and not decision.winner_variant:
            msg = "Winner variant name is required for rollout_winner completion"
            raise InvalidExperimentDataError(msg)
        if decision.winner_variant:
            variant_names = {v.name for v in self.variants}
            if decision.winner_variant.name not in variant_names:
                msg = f"Winner variant '{decision.winner_variant.name}' not found in experiment variants"
                raise InvalidExperimentDataError(msg)

    def mark_completed(self) -> None:
        self._status_transition(ExperimentStatus.COMPLETED)

    def archive(self) -> None:
        self._status_transition(ExperimentStatus.ARCHIVED)

    def _ensure_draft(self) -> None:
        if self.status != ExperimentStatus.DRAFT:
            msg = "Cannot modify revision while it is not in draft status"
            raise InvalidExperimentTransitionError(msg)

    def bump_config_version(self) -> None:
        self.config_version += 1
        self.updated_at = datetime.now(UTC)

    def rename(self, name: str) -> None:
        self._ensure_draft()
        self._validate_name(name)
        self._touch()

    def change_audience_share(self, audience_share: Decimal) -> None:
        self._ensure_draft()
        self._validate_audience_share(audience_share)
        self.audience_share = audience_share
        self._validate_variants(self.variants)
        self._touch()

    def set_variants(self, variants: list[Variant]) -> None:
        self._ensure_draft()
        self.variants = variants
        self._validate_variants(self.variants)
        self._touch()

    def set_description(self, description: str | None) -> None:
        self._ensure_draft()
        self.description = description
        self._touch()

    def set_primary_metric(self, primary_metric_id: MetricId | None) -> None:
        self._ensure_draft()
        self.primary_metric_id = primary_metric_id
        self._validate_metrics()
        self._touch()

    def set_metric_ids(self, metric_ids: list[MetricId]) -> None:
        self._ensure_draft()
        self.metric_ids = metric_ids
        self._validate_metrics()
        self._touch()

    def set_guardrail_ids(self, guardrail_ids: list[GuardrailId]) -> None:
        self._ensure_draft()
        self.guardrail_ids = guardrail_ids
        self._touch()
