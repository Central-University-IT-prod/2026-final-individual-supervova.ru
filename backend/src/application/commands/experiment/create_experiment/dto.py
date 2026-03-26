from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class VariantInput:
    name: str
    value: str | int | float | bool | Decimal
    weight: Decimal
    is_control: bool


@dataclass(frozen=True)
class CreateExperimentInput:
    flag_key: str
    name: str
    audience_share: Decimal
    variants: list[VariantInput]
    description: str | None = None
    targeting_rule_raw: str | None = None
    primary_metric_id: UUID | None = None
    metric_ids: list[UUID] = field(default_factory=list)
    guardrail_ids: list[UUID] = field(default_factory=list)
