from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class UserActiveCheckResult:
    active_ids: tuple[UserId, ...]
    inactive_ids: tuple[UserId, ...]
    not_found_ids: tuple[UserId, ...]

    def is_ok(self) -> bool:
        return not (self.inactive_ids or self.not_found_ids)
