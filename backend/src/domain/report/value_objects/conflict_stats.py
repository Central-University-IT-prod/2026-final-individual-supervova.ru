from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.report.value_objects.conflict_policy_stats import ConflictPolicyStats


@dataclass(frozen=True)
class ConflictStats:
    per_policy: tuple[ConflictPolicyStats, ...]

    @property
    def total_wins(self) -> int:
        return sum(s.win_count for s in self.per_policy)

    @property
    def total_losses(self) -> int:
        return sum(s.lose_count for s in self.per_policy)

    @property
    def win_rate(self) -> Decimal:
        total = self.total_wins + self.total_losses
        if total == 0:
            return Decimal(0)
        return Decimal(self.total_wins) / Decimal(total)
