from src.domain.common.exceptions import DomainError


class InvalidGuardrailDataError(DomainError):
    pass


class GuardrailNotFoundError(DomainError):
    pass
