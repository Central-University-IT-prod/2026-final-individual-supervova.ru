from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal
    from uuid import UUID

    from src.domain.metric.value_objects.metric_id import MetricId


@dataclass(frozen=True)
class MetricResult:
    metric_id: MetricId
    variant_id: UUID | None
    value: Decimal | None
