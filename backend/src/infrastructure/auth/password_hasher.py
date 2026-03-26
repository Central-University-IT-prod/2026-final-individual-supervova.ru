from argon2 import PasswordHasher as Argon2Hasher
from argon2.exceptions import VerifyMismatchError

from src.domain.common.value_objects.hashed_string import HashedString


class Argon2PasswordHasher:
    def __init__(self) -> None:
        self._hasher = Argon2Hasher()

    def hash(self, secret: str) -> HashedString:
        return HashedString(value=self._hasher.hash(secret))

    def verify(self, secret: str, hashed: HashedString) -> bool:
        try:
            return self._hasher.verify(hashed.value, secret)
        except VerifyMismatchError:
            return False
