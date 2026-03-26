from typing import Any


class DomainError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class AlreadyExistsError(DomainError):
    def __init__(self, message: str, value: Any = None) -> None:
        super().__init__(message)
        self.value = value


class IsArchivedError(DomainError):
    def __init__(self, message: str, archived_values: list[Any] | None = None) -> None:
        super().__init__(message)
        self.archived_values: list[Any] = archived_values or []
