from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class PaginatedResult[T]:
    items: Sequence[T]
    total: int
