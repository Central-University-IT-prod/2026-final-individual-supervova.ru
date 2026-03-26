from src.domain.common.exceptions import DomainError


class TargetingRuleDSLParseError(DomainError):
    def __init__(self, message: str, position: int, near: str) -> None:
        self.position = position
        self.near = near
        super().__init__(message)


class TargetingRuleIncorrectContainsError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(message)
