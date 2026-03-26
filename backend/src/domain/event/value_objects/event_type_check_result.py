from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.event.value_objects.event_type_id import EventTypeId


@dataclass(frozen=True)
class EventTypeCheckResult:
    ok_ids: tuple[EventTypeId, ...]
    archived_ids: tuple[EventTypeId, ...]
    not_found_ids: tuple[EventTypeId, ...]

    def is_ok(self) -> bool:
        return not (self.archived_ids or self.not_found_ids)
