from datetime import datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction


class GenerateReportSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    experiment_id: UUID = Field(alias="experimentId")
    from_: datetime = Field(alias="from")
    to: datetime = Field(alias="to")

    @model_validator(mode="after")
    def validate_window(self) -> Self:
        if self.from_ >= self.to:
            msg = "'from' must be before 'to'"
            raise ValueError(msg)
        now = datetime.now(self.to.tzinfo)
        if self.to > now:
            msg = "'to' must not be in the future"
            raise ValueError(msg)
        return self


class MetricResultResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    metric_id: UUID = Field(alias="metricId")
    variant_id: UUID | None = Field(default=None, alias="variantId")
    value: Decimal | None = None


class ConflictPolicyStatsResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    conflict_type: str = Field(alias="conflictType")
    win_count: int = Field(alias="winCount")
    lose_count: int = Field(alias="loseCount")
    win_rate: Decimal = Field(alias="winRate")


class ConflictStatsResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    win_rate: Decimal = Field(alias="winRate")
    per_policy: list[ConflictPolicyStatsResponseSchema] = Field(alias="perPolicy")


class GuardrailTriggerResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    guardrail_id: UUID | None = Field(default=None, alias="guardrailId")
    metric_id: UUID = Field(alias="metricId")
    threshold: Decimal
    observation_window_seconds: int = Field(alias="observationWindowSeconds")
    action: GuardrailAction
    actual_metric_value: Decimal = Field(alias="actualMetricValue")
    triggered_at: datetime = Field(alias="triggeredAt")


class MetricDynamicsPointSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    metric_id: UUID = Field(alias="metricId")
    variant_id: UUID | None = Field(default=None, alias="variantId")
    value: Decimal | None = None
    computed_at: datetime = Field(alias="computedAt")


class ReportResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    experiment_id: UUID = Field(alias="experimentId")
    from_: datetime = Field(alias="from")
    to: datetime = Field(alias="to")
    metric_results: list[MetricResultResponseSchema] = Field(alias="metricResults")
    conflict_stats: ConflictStatsResponseSchema | None = Field(default=None, alias="conflictStats")
    guardrail_triggers: list[GuardrailTriggerResponseSchema] = Field(alias="guardrailTriggers")
    metric_dynamics: list[MetricDynamicsPointSchema] = Field(default_factory=list, alias="metricDynamics")


class GetReportResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    experiment_id: UUID = Field(alias="experimentId")
    from_: datetime = Field(alias="from")
    to: datetime = Field(alias="to")
    metric_results: list[MetricResultResponseSchema] = Field(alias="metricResults")
    conflict_stats: ConflictStatsResponseSchema | None = Field(default=None, alias="conflictStats")
    guardrail_triggers: list[GuardrailTriggerResponseSchema] = Field(alias="guardrailTriggers")
    metric_dynamics: list[MetricDynamicsPointSchema] = Field(default_factory=list, alias="metricDynamics")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
