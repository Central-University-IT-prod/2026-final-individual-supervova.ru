import uuid
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.guardrail_checker import GuardrailChecker
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.infrastructure.scheduler.worker import GuardrailScheduler
from tests.integration.commands.conftest import (
    seed_event,
    seed_experiment_with_revision,
    seed_feature_flag,
    seed_guardrail,
    seed_metric,
    seed_user,
)


@pytest.fixture
async def seeded_experiment_with_guardrail(
    test_session: AsyncSession,
) -> tuple[uuid.UUID, uuid.UUID]:
    # Needs a UoW specifically for seeding
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

    session_maker = async_sessionmaker(bind=test_session.bind, expire_on_commit=False)
    uow = SqlAlchemyUnitOfWork(session_maker)

    # Define an owner
    owner_id = await seed_user(uow)

    # 1. Feature flag
    flag = await seed_feature_flag(uow, owner_id=owner_id)

    # 2. Metric
    event = await seed_event(uow, key="scheduler_test_event", name="Test Event")
    metric = await seed_metric(uow, event_id=event.id, key="scheduler_test_metric")

    # 3. Guardrail (threshold = 100, action = PAUSE)
    guardrail = await seed_guardrail(
        uow,
        metric_id=metric.id,
        threshold=Decimal(100),
        observation_window_seconds=86400,
        action=GuardrailAction.PAUSE,
    )

    # 4. Running Experiment
    _experiment, revision = await seed_experiment_with_revision(
        uow,
        flag_id=flag.id,
        owner_id=owner_id,
        status=ExperimentStatus.RUNNING,
    )

    # Add guardrail to revision
    from sqlalchemy.orm import selectinload

    from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel

    async with uow as u:
        rev_db = await u.session.get(
            ExperimentRevisionModel, revision.id, options=[selectinload(ExperimentRevisionModel.guardrails)]
        )
        if rev_db:
            rev_db.guardrails.append(guardrail)
            await u.commit()

    return revision.id, metric.id


class MockMetricLogReader:
    async def read_latest(self, *_: object, **__: object) -> list:
        return []


class MockMetricRefresher:
    def __init__(self) -> None:
        self.called = False

    async def refresh_metrics_for_running_experiments(self) -> None:
        self.called = True


@pytest.mark.asyncio
class TestGuardrailScheduler:
    async def test_scheduler_executes_refresher_and_checker(
        self, test_session: AsyncSession, seeded_experiment_with_guardrail: tuple[uuid.UUID, uuid.UUID]
    ) -> None:
        _revision_id, _metric_id = seeded_experiment_with_guardrail

        from src.infrastructure.persistence.postgres.gateways.guardrail_checker import SqlAlchemyGuardrailChecker

        mock_log_reader = MockMetricLogReader()
        _checker = SqlAlchemyGuardrailChecker(test_session, mock_log_reader)  # type: ignore[arg-type]
        mock_refresher = MockMetricRefresher()
        GuardrailScheduler(mock_refresher, _checker, test_session)

        # Test with fully mocked checker and refresher
        class MockChecker(GuardrailChecker):
            def __init__(self) -> None:
                self.called = False

            async def check_active_guardrails(self) -> None:
                self.called = True

        mock_checker = MockChecker()
        mock_refresher_2 = MockMetricRefresher()
        scheduler_with_mock = GuardrailScheduler(mock_refresher_2, mock_checker, test_session)

        await scheduler_with_mock.execute()

        assert mock_refresher_2.called is True
        assert mock_checker.called is True
