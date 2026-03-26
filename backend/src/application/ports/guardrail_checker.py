from __future__ import annotations

from typing import Protocol


class GuardrailChecker(Protocol):
    async def check_active_guardrails(self) -> None: ...
