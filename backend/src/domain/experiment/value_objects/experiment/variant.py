from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal

    from src.domain.common.value_objects.allowable_types import AllowableTypes


@dataclass(frozen=True)
class Variant:
    name: str
    value: AllowableTypes
    weight: Decimal
    is_control: bool
