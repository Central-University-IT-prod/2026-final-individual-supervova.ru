from dataclasses import dataclass


@dataclass(frozen=True)
class HashedString:
    value: str
