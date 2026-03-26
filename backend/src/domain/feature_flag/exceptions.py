from src.domain.common.exceptions import AlreadyExistsError, DomainError


class InvalidFeatureFlagDataError(DomainError):
    pass


class FeatureFlagNotFoundError(DomainError):
    pass


class FeatureFlagKeyAlreadyExistsError(AlreadyExistsError):
    pass


class OwnerIsInactiveError(DomainError):
    pass
