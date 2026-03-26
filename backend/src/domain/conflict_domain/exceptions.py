from src.domain.common.exceptions import AlreadyExistsError, DomainError


class InvalidConflictDomainDataError(DomainError):
    pass


class ConflictDomainNotFoundError(DomainError):
    pass


class ConflictDomainAlreadyExistsError(AlreadyExistsError):
    pass
