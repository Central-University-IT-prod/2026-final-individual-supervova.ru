from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.metric.exceptions import InvalidMetricDataError
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType

if TYPE_CHECKING:
    from src.domain.metric.value_objects.event_computation_settings import (
        EventComputationSettings,
    )
    from src.domain.metric.value_objects.metric_id import MetricId

METRIC_KEY_REGEX = re.compile(r"^[a-z][a-z0-9_]{2,128}$")
METRIC_NAME_MIN_LENGTH = 3
METRIC_NAME_MAX_LENGTH = 256

PERCENTILE_MIN = 0
PERCENTILE_MAX = 100

NUMERIC_COMPUTATION_TYPES = frozenset(
    {
        ComputationType.SUM,
        ComputationType.AVG,
        ComputationType.PERCENTILE,
        ComputationType.MAX,
        ComputationType.MIN,
    }
)


@dataclass
class Metric(BaseEntity):
    id: MetricId | None
    key: str
    name: str
    computation_type: ComputationType
    aggregation_unit: AggregationUnit
    computation_settings: EventComputationSettings
    description: str | None = None

    def __post_init__(self) -> None:
        self._validate_key()
        self._validate_name()
        self._validate_event_keys()
        self._validate_percentile()
        self._validate_field_keys()

    def _validate_key(self) -> None:
        if not re.fullmatch(METRIC_KEY_REGEX, self.key):
            msg = (
                "Metric key must start with a lowercase letter, "
                "contain only lowercase letters, digits and underscores, "
                "and be between 3 and 128 characters long"
            )
            raise InvalidMetricDataError(msg)

    def _validate_name(self) -> None:
        stripped = self.name.strip()
        if not METRIC_NAME_MIN_LENGTH <= len(stripped) <= METRIC_NAME_MAX_LENGTH:
            msg = (
                f"Metric name must be between {METRIC_NAME_MIN_LENGTH} "
                f"and {METRIC_NAME_MAX_LENGTH} characters long (inclusive)"
            )
            raise InvalidMetricDataError(msg)
        self.name = stripped

    def _validate_event_keys(self) -> None:
        if self.computation_type == ComputationType.RATE:
            if not self.computation_settings.denominator_event_id:
                msg = "denominator_event_id field is required when computation_type is RATE"
                raise InvalidMetricDataError(msg)
        elif self.computation_settings.denominator_event_id is not None:
            msg = "denominator_event_id field must be None when computation_type is not RATE"
            raise InvalidMetricDataError(msg)

    def _validate_percentile(self) -> None:
        if self.computation_type == ComputationType.PERCENTILE:
            if self.computation_settings.percentile_value is None:
                msg = "percentile_value is required when computation_type is PERCENTILE"
                raise InvalidMetricDataError(msg)
            if not PERCENTILE_MIN < self.computation_settings.percentile_value < PERCENTILE_MAX:
                msg = f"percentile_value must be between {PERCENTILE_MIN} and {PERCENTILE_MAX} (exclusive)"
                raise InvalidMetricDataError(msg)
        elif self.computation_settings.percentile_value is not None:
            msg = "percentile_value must be None when computation_type is not PERCENTILE"
            raise InvalidMetricDataError(msg)

    def _validate_field_keys(self) -> None:
        if self.computation_type in NUMERIC_COMPUTATION_TYPES and not self.computation_settings.event_field_key:
            msg = f"event_field_key is required when computation_type is {self.computation_type.value}"
            raise InvalidMetricDataError(msg)
        if (
            self.computation_type == ComputationType.RATE
            and self.computation_settings.event_field_key
            and not self.computation_settings.denominator_event_field_key
        ):
            msg = "denominator_event_field_key is required for RATE when event_field_key is set"
            raise InvalidMetricDataError(msg)
        if (
            self.computation_type not in NUMERIC_COMPUTATION_TYPES
            and self.computation_type != ComputationType.RATE
            and self.computation_settings.event_field_key is not None
        ):
            msg = f"event_field_key must be None when computation_type is {self.computation_type.value}"
            raise InvalidMetricDataError(msg)
        if (
            self.computation_type != ComputationType.RATE
            and self.computation_settings.denominator_event_field_key is not None
        ):
            msg = "denominator_event_field_key must be None when computation_type is not RATE"
            raise InvalidMetricDataError(msg)
        if self.aggregation_unit == AggregationUnit.SUBJECT and self.computation_type == ComputationType.PERCENTILE:
            msg = "For subject aggregation unit PERCENTILE computation type is not allowed"
            raise InvalidMetricDataError(msg)
        if self.aggregation_unit == AggregationUnit.SUBJECT and self.computation_type == ComputationType.RATE:
            msg = "For subject aggregation unit RATE computation type is not allowed"
            raise InvalidMetricDataError(msg)

    def set_name(self, name: str) -> None:
        stripped = name.strip()
        if not METRIC_NAME_MIN_LENGTH <= len(stripped) <= METRIC_NAME_MAX_LENGTH:
            msg = (
                f"Metric name must be between {METRIC_NAME_MIN_LENGTH} "
                f"and {METRIC_NAME_MAX_LENGTH} characters long (inclusive)"
            )
            raise InvalidMetricDataError(msg)
        self.name = stripped
        self._touch()

    def set_description(self, description: str | None) -> None:
        self.description = description
        self._touch()
