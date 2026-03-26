from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.common.value_objects.unset import UNSET, UnsetType
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType


@dataclass(frozen=True)
class UpdateMetricInput:
    name: str | UnsetType = UNSET
    description: str | None | UnsetType = UNSET


@dataclass(frozen=True)
class UpdateMetricOutput:
    id: UUID
    key: str
    name: str
    computation_type: ComputationType
    aggregation_unit: AggregationUnit
    computation_settings: EventComputationSettingsDto
    description: str | None
    created_at: datetime
    updated_at: datetime
