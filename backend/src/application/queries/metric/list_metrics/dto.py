from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.application.queries.metric.common_dto import (
    EventComputationSettingsDto,
    EventIncludedDto,
)
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType


@dataclass(frozen=True)
class ListMetricsItem:
    id: UUID
    key: str
    name: str
    computation_type: ComputationType
    aggregation_unit: AggregationUnit
    computation_settings: EventComputationSettingsDto
    description: str | None
    created_at: datetime
    updated_at: datetime
    events: list[EventIncludedDto] = field(default_factory=list)


@dataclass(frozen=True)
class ListMetricsOutput:
    items: list[ListMetricsItem]
    limit: int
    offset: int
    total: int
