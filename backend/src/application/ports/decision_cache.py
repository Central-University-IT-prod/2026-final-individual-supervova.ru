from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID


class DecisionCache(Protocol):
    async def add_decision(self, subject_id: str, decision_id: UUID) -> None: ...
    async def is_valid_decision(self, subject_id: str, decision_id: UUID) -> bool: ...
