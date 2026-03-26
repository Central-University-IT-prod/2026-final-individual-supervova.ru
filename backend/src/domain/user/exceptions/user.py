from src.domain.common.exceptions import AlreadyExistsError, DomainError


class InvalidUserDataError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass


class InvalidRefreshTokenError(DomainError):
    pass


class UserEmailAlreadyExistsError(AlreadyExistsError):
    pass


class UserNameAlreadyExistsError(AlreadyExistsError):
    pass


class UserNotFoundError(DomainError):
    pass


class ApproversNotFoundError(DomainError):
    pass


class UserIsNotApproverError(DomainError):
    pass


class CantEditApproverFieldsError(DomainError):
    pass


class InactiveUserError(DomainError):
    def __init__(self, message: str, inactive_values: list | None = None) -> None:
        super().__init__(message)
        self.inactive_values: list = inactive_values or []
