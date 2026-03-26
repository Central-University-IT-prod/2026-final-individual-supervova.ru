import re
from typing import TYPE_CHECKING, Any, Self, cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.domain.common.exceptions import AlreadyExistsError
from src.domain.conflict_domain.exceptions import ConflictDomainAlreadyExistsError
from src.domain.event.exceptions import EventKeyAlreadyExistsError
from src.domain.feature_flag.exceptions import FeatureFlagKeyAlreadyExistsError
from src.domain.metric.exceptions import MetricKeyAlreadyExistsError
from src.domain.user.exceptions.user import (
    UserEmailAlreadyExistsError,
    UserNameAlreadyExistsError,
)
from src.infrastructure.persistence.postgres.repositories.conflict_domain import SqlAlchemyConflictDomainRepository
from src.infrastructure.persistence.postgres.repositories.decision import SqlAlchemyDecisionRepository
from src.infrastructure.persistence.postgres.repositories.event import SqlAlchemyEventRepository
from src.infrastructure.persistence.postgres.repositories.experiment import SqlAlchemyExperimentRepository
from src.infrastructure.persistence.postgres.repositories.experiment_review import SqlAlchemyExperimentReviewRepository
from src.infrastructure.persistence.postgres.repositories.experiment_revision import SqlAlchemyRevisionRepository
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.guardrail import SqlAlchemyGuardrailRepository
from src.infrastructure.persistence.postgres.repositories.metric import SqlAlchemyMetricRepository
from src.infrastructure.persistence.postgres.repositories.refresh_token import SqlAlchemyRefreshTokenRepository
from src.infrastructure.persistence.postgres.repositories.report import SqlAlchemyReportRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

if TYPE_CHECKING:
    from collections.abc import Mapping

# the idea is bring from https://github.com/ivan-borovets/fastapi-clean-example/blob/master/src/app/infrastructure/adapters/main_flusher_sqla.py
_CONSTRAINT_MAP: dict[str, tuple[type[AlreadyExistsError], str]] = {
    "uq_users_username": (UserNameAlreadyExistsError, "username"),
    "uq_users_email": (UserEmailAlreadyExistsError, "email"),
    "uq_feature_flags_key": (FeatureFlagKeyAlreadyExistsError, "key"),
    "uq_events_key": (EventKeyAlreadyExistsError, "key"),
    "uq_metrics_key": (MetricKeyAlreadyExistsError, "key"),
    "uq_conflict_domains_name": (ConflictDomainAlreadyExistsError, "name"),
}


def _extract_param(exc: IntegrityError, param_key: str) -> str:
    if isinstance(exc.params, dict):
        params: Mapping[str, Any] = cast("Mapping[str, Any]", exc.params)
        return str(params.get(param_key, "unknown"))

    detail = str(exc.orig) if exc.orig else str(exc)
    match = re.search(rf"\({param_key}\)=\(([^)]+)\)", detail)
    if match:
        return match.group(1)

    return "unknown"


def _raise_for_integrity(exc: IntegrityError) -> None:
    detail = str(exc.orig) if exc.orig else str(exc)
    for constraint_name, (error_cls, param_key) in _CONSTRAINT_MAP.items():
        if constraint_name in detail:
            value = _extract_param(exc, param_key)
            msg = f"Already exists: {value}"
            raise error_cls(msg, value=value) from exc
    raise exc


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            msg = "UnitOfWork is not entered. Use 'async with uow:' first."
            raise RuntimeError(msg)
        return self._session

    async def __aenter__(self) -> Self:
        self._session = self._session_factory()

        self.conflict_domains = SqlAlchemyConflictDomainRepository(self._session)
        self.decisions = SqlAlchemyDecisionRepository(self._session)
        self.events = SqlAlchemyEventRepository(self._session)
        self.experiments = SqlAlchemyExperimentRepository(self._session)
        self.experiment_revisions = SqlAlchemyRevisionRepository(self._session)
        self.experiment_reviews = SqlAlchemyExperimentReviewRepository(self._session)
        self.guardrails = SqlAlchemyGuardrailRepository(self._session)
        self.feature_flags = SqlAlchemyFeatureFlagRepository(self._session)
        self.metrics = SqlAlchemyMetricRepository(self._session)
        self.reports = SqlAlchemyReportRepository(self._session)
        self.refresh_tokens = SqlAlchemyRefreshTokenRepository(self._session)
        self.users = SqlAlchemyUserRepository(self._session)

        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        if exc_val is not None:
            await self._session.rollback()
        await self._session.close()

    async def flush(self) -> None:
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            _raise_for_integrity(exc)

    async def commit(self) -> None:
        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            _raise_for_integrity(exc)

    async def rollback(self) -> None:
        await self._session.rollback()
