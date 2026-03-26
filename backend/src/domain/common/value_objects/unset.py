from typing import Final


# Source: chatgpt tip me to do this type
class UnsetType:
    __slots__ = ()

    def __repr__(self) -> str:
        return "UnsetType"

    def __bool__(self) -> bool:
        return False


UNSET: Final[UnsetType] = UnsetType()
