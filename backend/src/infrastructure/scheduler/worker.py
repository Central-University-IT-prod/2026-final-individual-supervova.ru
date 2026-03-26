import logging
from typing import Any, ClassVar

from arq import cron
from arq.connections import RedisSettings
from dishka.integrations.arq import FromDishka, inject, setup_dishka
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.guardrail_checker import GuardrailChecker
from src.application.ports.metric_refresher import MetricRefresher
from src.application.ports.notification_dispatcher import NotificationDispatcher
from src.infrastructure.config.settings import settings
from src.infrastructure.di.container import create_container

logger = logging.getLogger(__name__)


class GuardrailScheduler:
    def __init__(
        self,
        refresher: MetricRefresher,
        checker: GuardrailChecker,
        session: AsyncSession,
    ) -> None:
        self._refresher = refresher
        self._checker = checker
        self._session = session

    async def execute(self) -> None:
        try:
            await self._refresher.refresh_metrics_for_running_experiments()
            await self._checker.check_active_guardrails()
            await self._session.commit()
        except Exception:
            logger.exception("Guardrail scheduler failed")
            await self._session.rollback()


@inject
async def check_guardrails(
    ctx: dict[str, Any],
    refresher: FromDishka[MetricRefresher],
    checker: FromDishka[GuardrailChecker],
    session: FromDishka[AsyncSession],
) -> None:
    scheduler = GuardrailScheduler(refresher, checker, session)
    await scheduler.execute()


@inject
async def flush_batched_notifications(
    ctx: dict[str, Any],
    dispatcher: FromDishka[NotificationDispatcher],
) -> None:
    try:
        await dispatcher.flush_batches()
    except Exception:
        logger.exception("Batch notification flush failed")


class WorkerSettings:
    redis_settings: ClassVar[RedisSettings] = RedisSettings(host=settings.REDIS_HOST, port=settings.REDIS_PORT)
    cron_jobs: ClassVar[list[Any]] = [
        cron(check_guardrails, minute=set(range(60))),
        cron(flush_batched_notifications, minute=set(range(60))),
    ]


if __name__ == "__main__":
    from arq.worker import run_worker

    container = create_container()
    setup_dishka(container, WorkerSettings)
    run_worker(WorkerSettings)
else:
    container = create_container()
    setup_dishka(container, WorkerSettings)
