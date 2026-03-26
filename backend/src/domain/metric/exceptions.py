from src.domain.common.exceptions import AlreadyExistsError, DomainError


class InvalidMetricDataError(DomainError):
    pass


class MetricNotFoundError(DomainError):
    pass


class MetricKeyAlreadyExistsError(AlreadyExistsError):
    pass
