from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


@dataclass(frozen=True)
class ConflictPolicyStats:
    conflict_type: ConflictPolicy
    win_count: int
    lose_count: int

    @property
    def win_rate(self) -> Decimal:
        total = self.win_count + self.lose_count
        if total == 0:
            return Decimal(0)
        return Decimal(self.win_count) / Decimal(total)
