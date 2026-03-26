from datetime import datetime
from decimal import Decimal
from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.domain.experiment.value_objects.experiment.completion_reason import CompletionReason
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.review.review_action import ReviewAction


class VariantSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(min_length=1)
    value: Any
    weight: Decimal = Field(gt=0)
    is_control: bool = Field(alias="isControl")


class ExperimentCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    flag_key: str = Field(alias="flagKey", min_length=1)
    name: str = Field(min_length=3, max_length=256)
    audience_share: Decimal = Field(alias="audienceShare", gt=0, le=1)
    variants: list[VariantSchema] = Field(min_length=1)
    description: str | None = None
    targeting_rule_raw: str | None = Field(default=None, alias="targetingRule")
    primary_metric_id: UUID | None = Field(default=None, alias="primaryMetricId")
    metric_ids: list[UUID] = Field(default_factory=list, alias="metricIds")
    guardrail_ids: list[UUID] = Field(default_factory=list, alias="guardrailIds")

    @model_validator(mode="after")
    def validate_experiment_rules(self) -> Self:
        total_weight = sum(v.weight for v in self.variants)
        if total_weight != self.audience_share:
            msg = "Sum of variant weights must equal audienceShare"
            raise ValueError(msg)

        control_count = sum(1 for v in self.variants if v.is_control)
        if control_count != 1:
            msg = "Experiment must have exactly one control variant"
            raise ValueError(msg)

        if self.primary_metric_id is not None and self.primary_metric_id not in self.metric_ids:
            msg = "primaryMetricId must be included in metricIds"
            raise ValueError(msg)

        return self


class UpdateVariantSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(min_length=1)
    value: Any
    weight: Decimal = Field(gt=0)
    is_control: bool = Field(alias="isControl")


class ExperimentUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = Field(default=None, min_length=3, max_length=256)
    audience_share: Decimal | None = Field(default=None, alias="audienceShare", gt=0, le=1)
    variants: list[UpdateVariantSchema] | None = None
    description: str | None = None
    targeting_rule_raw: str | None = Field(default=None, alias="targetingRule")
    primary_metric_id: UUID | None = Field(default=None, alias="primaryMetricId")
    metric_ids: list[UUID] | None = Field(default=None, alias="metricIds")
    guardrail_ids: list[UUID] | None = Field(default=None, alias="guardrailIds")

    @model_validator(mode="after")
    def validate_update_rules(self) -> Self:
        if self.variants is not None and self.audience_share is not None:
            total_weight = sum(v.weight for v in self.variants)
            if total_weight != self.audience_share:
                msg = "Sum of variant weights must equal audienceShare"
                raise ValueError(msg)

        if self.variants is not None:
            control_count = sum(1 for v in self.variants if v.is_control)
            if control_count != 1:
                msg = "Experiment must have exactly one control variant"
                raise ValueError(msg)

        if (
            self.primary_metric_id is not None
            and self.metric_ids is not None
            and self.primary_metric_id not in self.metric_ids
        ):
            msg = "primaryMetricId must be included in metricIds"
            raise ValueError(msg)

        return self


class ReviewExperimentSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    action: ReviewAction
    comment: str | None = None


class CompleteExperimentSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    reason: CompletionReason
    comment: str = Field(min_length=1)
    winner_variant_name: str | None = Field(default=None, alias="winnerVariantName")

    @model_validator(mode="after")
    def validate_completion_rules(self) -> Self:
        if self.reason == CompletionReason.ROLLOUT_WINNER and not self.winner_variant_name:
            msg = "winnerVariantName is required when reason is rollout_winner"
            raise ValueError(msg)
        return self


class VariantResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    value: Any
    weight: Decimal
    is_control: bool = Field(alias="isControl")


class ReviewResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    review_id: UUID = Field(alias="reviewId")
    action: ReviewAction
    approver_id: UUID = Field(alias="approverId")
    comment: str | None = None
    created_at: datetime = Field(alias="createdAt")


class CompletionDecisionResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    reason: str
    comment: str
    winner_variant_name: str | None = Field(default=None, alias="winnerVariantName")


class ExperimentResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    experiment_id: UUID = Field(alias="experimentId")
    revision_id: UUID = Field(alias="revisionId")
    feature_flag_id: UUID = Field(alias="featureFlagId")
    owner_id: UUID = Field(alias="ownerId")
    name: str
    status: ExperimentStatus
    config_version: int = Field(alias="configVersion")
    audience_share: Decimal = Field(alias="audienceShare")
    variants: list[VariantResponseSchema]
    description: str | None = None
    primary_metric_id: UUID | None = Field(default=None, alias="primaryMetricId")
    metric_ids: list[UUID] = Field(alias="metricIds")
    guardrail_ids: list[UUID] = Field(alias="guardrailIds")
    priority: int
    bid: Decimal | None = None
    completion_decision: CompletionDecisionResponseSchema | None = Field(
        default=None,
        alias="completionDecision",
    )
    reviews: list[ReviewResponseSchema] = Field(default_factory=list)
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ExperimentOwnerResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    user_id: UUID = Field(alias="userId")
    username: str
    email: str
    full_name: str = Field(alias="fullName")


class ExperimentMetricResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    name: str
    computation_type: str = Field(alias="computationType")
    aggregation_unit: str = Field(alias="aggregationUnit")
    event_id: UUID = Field(alias="eventId")
    denominator_event_id: UUID | None = Field(default=None, alias="denominatorEventId")
    require_events_ids: list[UUID] = Field(alias="requireEventsIds")
    description: str | None = None
    percentile_value: float | None = Field(default=None, alias="percentileValue")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ExperimentGuardrailResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    metric_id: UUID = Field(alias="metricId")
    threshold: Decimal
    observation_window_seconds: int = Field(alias="observationWindowSeconds")
    action: str
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ExperimentConflictDomainResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    conflict_domain_id: UUID = Field(alias="conflictDomainId")
    name: str
    policy: str
    description: str | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ExperimentFeatureFlagResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    value_type: str = Field(alias="valueType")
    default_value: Any = Field(alias="defaultValue")
    description: str | None = None
    is_archived: bool = Field(alias="isArchived")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ExperimentDetailQueryVariantSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    value: Any
    weight: Decimal
    is_control: bool = Field(alias="isControl")


class ExperimentDetailQueryResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    experiment_id: UUID = Field(alias="experimentId")
    revision_id: UUID = Field(alias="revisionId")
    flag_key: str = Field(alias="flagKey")
    owner_id: UUID = Field(alias="ownerId")
    name: str
    status: ExperimentStatus
    config_version: int = Field(alias="configVersion")
    audience_share: Decimal = Field(alias="audienceShare")
    variants: list[ExperimentDetailQueryVariantSchema] = Field(default_factory=list)
    description: str | None = None
    primary_metric_id: UUID | None = Field(default=None, alias="primaryMetricId")
    metric_ids: list[UUID] = Field(default_factory=list, alias="metricIds")
    guardrail_ids: list[UUID] = Field(default_factory=list, alias="guardrailIds")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    owner: ExperimentOwnerResponseSchema | None = None
    metrics: list[ExperimentMetricResponseSchema] | None = None
    guardrails: list[ExperimentGuardrailResponseSchema] | None = None
    conflict_domains: list[ExperimentConflictDomainResponseSchema] | None = Field(
        default=None,
        alias="conflictDomains",
    )
    feature_flag: ExperimentFeatureFlagResponseSchema | None = Field(
        default=None,
        alias="featureFlag",
    )
    completion_decision: CompletionDecisionResponseSchema | None = Field(
        default=None,
        alias="completionDecision",
    )


class ExperimentListItemSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    experiment_id: UUID = Field(alias="experimentId")
    revision_id: UUID = Field(alias="revisionId")
    flag_key: str = Field(alias="flagKey")
    owner_id: UUID = Field(alias="ownerId")
    name: str
    status: ExperimentStatus
    config_version: int = Field(alias="configVersion")
    audience_share: Decimal = Field(alias="audienceShare")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    owner: ExperimentOwnerResponseSchema | None = None
    feature_flag: ExperimentFeatureFlagResponseSchema | None = Field(
        default=None,
        alias="featureFlag",
    )


class ExperimentListResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[ExperimentListItemSchema]
    total: int
    limit: int
    offset: int
