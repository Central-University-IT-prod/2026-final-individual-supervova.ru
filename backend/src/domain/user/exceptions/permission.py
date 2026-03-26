from src.domain.common.exceptions import DomainError


class NotEnoughPermissionError(DomainError):
    pass


class CannotReviewOwnExperimentError(DomainError):
    pass
