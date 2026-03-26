import re
import string
from dataclasses import dataclass

from src.domain.user.exceptions.user import InvalidUserDataError

PASSWORD_MIN_LENGTH = 8
PASSWORD_PATTERN = re.compile(
    r"^(?=.*[A-Za-z])"
    r"(?=.*\d)"
    rf"(?=.*[{re.escape(string.punctuation)}]).{{{PASSWORD_MIN_LENGTH},}}$"
)


@dataclass(frozen=True)
class Password:
    value: str

    def __post_init__(self) -> None:
        if not PASSWORD_PATTERN.fullmatch(self.value):
            msg = (
                "Password must be at least 8 characters long and contain "
                "at least one latin letter, one digit and one special character"
            )
            raise InvalidUserDataError(msg)
