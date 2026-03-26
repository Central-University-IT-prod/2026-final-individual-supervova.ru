from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.guardrail.entities.guardrail import Guardrail
    from src.domain.guardrail.value_objects.guardrail_id import GuardrailId


class GuardrailRepository(Protocol):
    async def save(self, guardrail: Guardrail) -> Guardrail: ...

    async def get_by_id(self, guardrail_id: GuardrailId) -> Guardrail | None: ...

    async def ensure_active(self, ids: Sequence[GuardrailId]) -> None: ...
