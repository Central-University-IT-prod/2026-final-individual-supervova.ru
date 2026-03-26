from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.presentation.api.schemas.event import EventTypeResponseSchema

_NUMERIC_COMPUTATION_TYPES = frozenset(
    {
        ComputationType.SUM,
        ComputationType.AVG,
        ComputationType.PERCENTILE,
        ComputationType.MAX,
        ComputationType.MIN,
    }
)

PERCENTILE_MIN = 0
PERCENTILE_MAX = 100


def _check_rate_fields(ct: ComputationType, denominator_event_id: UUID | None) -> None:
    if ct == ComputationType.RATE:
        if denominator_event_id is None:
            msg = "denominatorEventId is required when computationType is rate"
            raise ValueError(msg)
    elif denominator_event_id is not None:
        msg = "denominatorEventId must be null when computationType is not rate"
        raise ValueError(msg)


def _check_percentile_fields(ct: ComputationType, percentile_value: float | None) -> None:
    if ct == ComputationType.PERCENTILE:
        if percentile_value is None:
            msg = "percentileValue is required when computationType is percentile"
            raise ValueError(msg)
        if not (PERCENTILE_MIN < percentile_value < PERCENTILE_MAX):
            msg = f"percentileValue must be between {PERCENTILE_MIN} and {PERCENTILE_MAX} (exclusive)"
            raise ValueError(msg)
    elif percentile_value is not None:
        msg = "percentileValue must be null when computationType is not percentile"
        raise ValueError(msg)


def _check_event_field_keys(
    ct: ComputationType,
    event_field_key: str | None,
    denominator_event_field_key: str | None,
) -> None:
    if ct in _NUMERIC_COMPUTATION_TYPES and not event_field_key:
        msg = f"eventFieldKey is required when computationType is {ct.value}"
        raise ValueError(msg)

    if ct not in _NUMERIC_COMPUTATION_TYPES and ct != ComputationType.RATE and event_field_key is not None:
        msg = f"eventFieldKey must be null when computationType is {ct.value}"
        raise ValueError(msg)

    if ct == ComputationType.RATE and event_field_key and not denominator_event_field_key:
        msg = "denominatorEventFieldKey is required for rate when eventFieldKey is set"
        raise ValueError(msg)

    if ct != ComputationType.RATE and denominator_event_field_key is not None:
        msg = "denominatorEventFieldKey must be null when computationType is not rate"
        raise ValueError(msg)


class EventComputationSettingsSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    event_id: UUID = Field(alias="eventId")
    denominator_event_id: UUID | None = Field(default=None, alias="denominatorEventId")
    require_events_ids: list[UUID] = Field(default_factory=list, alias="requireEventsIds")
    percentile_value: float | None = Field(default=None, alias="percentileValue")
    event_field_key: str | None = Field(default=None, alias="eventFieldKey")
    denominator_event_field_key: str | None = Field(default=None, alias="denominatorEventFieldKey")


def _check_subject_restrictions(au: AggregationUnit, ct: ComputationType) -> None:
    if au == AggregationUnit.SUBJECT and ct == ComputationType.PERCENTILE:
        msg = "percentile computation type is not allowed for subject aggregation unit"
        raise ValueError(msg)

    if au == AggregationUnit.SUBJECT and ct == ComputationType.RATE:
        msg = "rate computation type is not allowed for subject aggregation unit"
        raise ValueError(msg)


class MetricCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str = Field(min_length=3, max_length=128, pattern=r"^[a-z][a-z0-9_]{2,128}$")
    name: str = Field(min_length=3, max_length=256)
    computation_type: ComputationType = Field(alias="computationType")
    aggregation_unit: AggregationUnit = Field(alias="aggregationUnit")
    computation_settings: EventComputationSettingsSchema = Field(alias="computationSettings")
    description: str | None = None

    @model_validator(mode="after")
    def validate_metric_rules(self) -> Self:
        _check_rate_fields(self.computation_type, self.computation_settings.denominator_event_id)
        _check_percentile_fields(self.computation_type, self.computation_settings.percentile_value)
        _check_event_field_keys(
            self.computation_type,
            self.computation_settings.event_field_key,
            self.computation_settings.denominator_event_field_key,
        )
        _check_subject_restrictions(self.aggregation_unit, self.computation_type)
        return self


class MetricUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = None
    description: str | None = None


class MetricResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    name: str
    computation_type: ComputationType = Field(alias="computationType")
    aggregation_unit: AggregationUnit = Field(alias="aggregationUnit")
    computation_settings: EventComputationSettingsSchema = Field(alias="computationSettings")
    description: str | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    events: list[EventTypeResponseSchema] | None = None


class MetricListItemSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    name: str
    computation_type: ComputationType = Field(alias="computationType")
    aggregation_unit: AggregationUnit = Field(alias="aggregationUnit")
    computation_settings: EventComputationSettingsSchema = Field(alias="computationSettings")
    description: str | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    events: list[EventTypeResponseSchema] | None = None


class MetricListResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[MetricListItemSchema]
    limit: int
    offset: int
    total: int
