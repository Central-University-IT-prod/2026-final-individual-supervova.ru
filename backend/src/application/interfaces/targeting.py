from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.targeting.value_objects.targeting_rule import TargetingRule


class TargetingRuleParser(Protocol):
    def parse(self, raw: str) -> TargetingRule: ...
