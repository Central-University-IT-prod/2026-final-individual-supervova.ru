from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType


@dataclass(frozen=True)
class CreateMetricInput:
    key: str
    name: str
    computation_type: ComputationType
    aggregation_unit: AggregationUnit
    computation_settings: EventComputationSettingsDto
    description: str | None = None


@dataclass(frozen=True)
class CreateMetricOutput:
    id: UUID
    key: str
    name: str
    computation_type: ComputationType
    aggregation_unit: AggregationUnit
    computation_settings: EventComputationSettingsDto
    description: str | None
    created_at: datetime
    updated_at: datetime
