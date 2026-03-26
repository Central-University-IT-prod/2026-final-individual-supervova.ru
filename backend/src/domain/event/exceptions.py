from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.common.exceptions import AlreadyExistsError, DomainError

if TYPE_CHECKING:
    from src.domain.event.value_objects.event_type_check_result import (
        EventTypeCheckResult,
    )


class InvalidEventTypeDataError(DomainError):
    pass


class EventTypeNotFoundError(DomainError):
    def __init__(
        self,
        message: str,
        check_result: EventTypeCheckResult | None = None,
    ) -> None:
        super().__init__(message)
        self.check_result = check_result


class EventTypeArchivedError(DomainError):
    pass


class EventKeyAlreadyExistsError(AlreadyExistsError):
    pass
