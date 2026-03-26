from datetime import datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope
from src.domain.guardrail.value_objects.observation_window import OBSERVATION_WINDOW_MIN_SECONDS

GUARDRAIL_THRESHOLD_MIN = Decimal(0)


class GuardrailCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    metric_id: UUID = Field(alias="metricId")
    threshold: Decimal
    observation_window_seconds: int = Field(alias="observationWindowSeconds")
    action: GuardrailAction
    scope: GuardrailScope = GuardrailScope.PER_VARIANT

    @model_validator(mode="after")
    def validate_guardrail_rules(self) -> Self:
        if self.threshold <= GUARDRAIL_THRESHOLD_MIN:
            msg = "threshold must be greater than 0"
            raise ValueError(msg)
        if self.observation_window_seconds < OBSERVATION_WINDOW_MIN_SECONDS:
            msg = f"observationWindowSeconds must be at least {OBSERVATION_WINDOW_MIN_SECONDS}"
            raise ValueError(msg)
        return self


class GuardrailUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    threshold: Decimal | None = None
    observation_window_seconds: int | None = Field(default=None, alias="observationWindowSeconds")
    action: GuardrailAction | None = None

    @model_validator(mode="after")
    def validate_update_rules(self) -> Self:
        if self.threshold is not None and self.threshold <= GUARDRAIL_THRESHOLD_MIN:
            msg = "threshold must be greater than 0"
            raise ValueError(msg)
        if (
            self.observation_window_seconds is not None
            and self.observation_window_seconds < OBSERVATION_WINDOW_MIN_SECONDS
        ):
            msg = f"observationWindowSeconds must be at least {OBSERVATION_WINDOW_MIN_SECONDS}"
            raise ValueError(msg)
        return self


class GuardrailResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    metric_id: UUID = Field(alias="metricId")
    threshold: Decimal
    observation_window_seconds: int = Field(alias="observationWindowSeconds")
    action: GuardrailAction
    scope: GuardrailScope
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class GuardrailListItemSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    metric_id: UUID = Field(alias="metricId")
    threshold: Decimal
    observation_window_seconds: int = Field(alias="observationWindowSeconds")
    action: GuardrailAction
    scope: GuardrailScope
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class GuardrailListResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GuardrailListItemSchema]
    limit: int
    offset: int
    total: int
