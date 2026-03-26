from typing import Protocol

from src.domain.common.value_objects.hashed_string import HashedString


class PasswordHasher(Protocol):
    def hash(self, secret: str) -> HashedString: ...

    def verify(self, secret: str, hashed: HashedString) -> bool: ...
