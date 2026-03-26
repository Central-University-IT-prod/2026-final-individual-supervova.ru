from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class DSLTerm(ABC):
    priority: int

    @abstractmethod
    def __str__(self) -> str: ...

    @abstractmethod
    def normalize_str(self) -> str: ...

    @abstractmethod
    def calculate(self, values: dict[str, Any]) -> bool: ...

    @abstractmethod
    def optimize(self) -> DSLTerm: ...

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DSLTerm):
            return NotImplemented
        return type(self) is type(other) and self.normalize_str() == other.normalize_str()

    def __hash__(self) -> int:
        return hash((type(self), self.normalize_str()))
