from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.common.value_objects.unset import UNSET, UnsetType

if TYPE_CHECKING:
    from decimal import Decimal
    from uuid import UUID

    from src.domain.common.value_objects.allowable_types import AllowableTypes


@dataclass(frozen=True)
class UpdateVariantInput:
    name: str
    value: AllowableTypes
    weight: Decimal
    is_control: bool


@dataclass(frozen=True)
class UpdateExperimentInput:
    experiment_id: UUID
    name: str | UnsetType = UNSET
    audience_share: Decimal | UnsetType = UNSET
    variants: list[UpdateVariantInput] | UnsetType = UNSET
    description: str | None | UnsetType = UNSET
    targeting_rule_raw: str | None | UnsetType = UNSET
    primary_metric_id: UUID | None | UnsetType = UNSET
    metric_ids: list[UUID] | UnsetType = UNSET
    guardrail_ids: list[UUID] | UnsetType = UNSET
