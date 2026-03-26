from src.domain.common.exceptions import AlreadyExistsError, DomainError


class InvalidExperimentDataError(DomainError):
    pass


class ExperimentNotFoundError(DomainError):
    pass


class InvalidExperimentTransitionError(DomainError):
    pass


class ExperimentAlreadyExistsForFlagError(AlreadyExistsError):
    pass


class VariantValueTypeMismatchError(DomainError):
    pass
