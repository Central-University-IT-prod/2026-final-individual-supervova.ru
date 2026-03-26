from dataclasses import dataclass

from src.domain.targeting.value_objects.term import DSLTerm


@dataclass(frozen=True)
class TargetingRule:
    raw: str
    term: DSLTerm | None = None
