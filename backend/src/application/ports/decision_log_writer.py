from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.decision.entities import Decision


class DecisionLogWriter(Protocol):
    async def log_decision(self, decision: Decision) -> None: ...
