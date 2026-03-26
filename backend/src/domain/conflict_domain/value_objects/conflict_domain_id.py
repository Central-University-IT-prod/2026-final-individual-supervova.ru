from dataclasses import dataclass

from src.domain.common.value_objects.base_id import BaseId


@dataclass(frozen=True)
class ConflictDomainId(BaseId):
    pass
