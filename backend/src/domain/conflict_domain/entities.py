from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.conflict_domain.exceptions import InvalidConflictDomainDataError

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
    from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


CONFLICT_DOMAIN_NAME_MAX_LENGTH = 128


@dataclass
class ConflictDomain(BaseEntity):
    id: ConflictDomainId | None
    name: str
    policy: ConflictPolicy
    description: str | None = None

    def __post_init__(self) -> None:
        self._validate_name(self.name)

    def _validate_name(self, name: str) -> None:
        stripped = name.strip()
        if not stripped or len(stripped) > CONFLICT_DOMAIN_NAME_MAX_LENGTH:
            msg = f"Conflict domain name must be between 1 and {CONFLICT_DOMAIN_NAME_MAX_LENGTH} characters"
            raise InvalidConflictDomainDataError(msg)
        self.name = stripped

    def rename(self, name: str) -> None:
        self._validate_name(name)
        self._touch()

    def set_description(self, description: str | None) -> None:
        self.description = description
        self._touch()
