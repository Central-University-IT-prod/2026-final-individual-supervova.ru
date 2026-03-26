from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.experiment.value_objects.experiment.variant import Variant
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_experiment(
    *,
    experiment_id: ExperimentId | None = None,
    owner_id: UserId | None = None,
    flag_id: FeatureFlagId | None = None,
) -> Experiment:
    return Experiment(
        id=experiment_id or ExperimentId(uuid7()),
        owner_id=owner_id or UserId(uuid7()),
        feature_flag_id=flag_id or FeatureFlagId(uuid7()),
    )


def make_revision(
    *,
    revision_id: RevisionId | None = None,
    experiment_id: ExperimentId | None = None,
    status: ExperimentStatus = ExperimentStatus.DRAFT,
    audience_share: Decimal = Decimal("0.5"),
    name: str = "Test Experiment",
    variants: list[Variant] | None = None,
) -> ExperimentRevision:
    if variants is None:
        variants = [Variant(name="control", value="on", weight=audience_share, is_control=True)]
    return ExperimentRevision(
        id=revision_id or RevisionId(uuid7()),
        experiment_id=experiment_id or ExperimentId(uuid7()),
        name=name,
        config_version=1,
        status=status,
        audience_share=audience_share,
        variants=variants,
    )


async def _save_experiment_with_id(experiment: Experiment) -> Experiment:
    if experiment.id is None:
        experiment.id = ExperimentId(uuid7())
    return experiment


async def _save_revision_with_id(revision: ExperimentRevision) -> ExperimentRevision:
    if revision.id is None:
        revision.id = RevisionId(uuid7())
    return revision


def mock_uow_with_experiments(uow: MagicMock | None = None) -> MagicMock:
    if uow is None:
        uow = mock_uow()
    uow.experiments = MagicMock()
    uow.experiments.save = AsyncMock(side_effect=_save_experiment_with_id)
    uow.experiments.get_by_id = AsyncMock(return_value=None)

    uow.experiment_revisions = MagicMock()
    uow.experiment_revisions.save = AsyncMock(side_effect=_save_revision_with_id)
    uow.experiment_revisions.get_current_revision_by_experiment_id = AsyncMock(return_value=None)
    uow.experiment_revisions.get_current_status_by_feature_flag_id = AsyncMock(return_value=None)
    uow.experiment_revisions.get_active_status_by_feature_flag_id = AsyncMock(return_value=None)
    uow.experiment_revisions.get_running_or_paused_by_flag_key = AsyncMock(return_value=None)
    uow.experiment_revisions.get_active_by_flag_keys = AsyncMock(return_value=[])

    uow.experiment_reviews = MagicMock()
    uow.experiment_reviews.save = AsyncMock(side_effect=lambda r: r)
    uow.experiment_reviews.count_approvals_for_revision = AsyncMock(return_value=0)
    uow.experiment_reviews.get_by_revision_id = AsyncMock(return_value=[])

    uow.feature_flags = MagicMock()
    uow.feature_flags.get_by_id = AsyncMock(return_value=None)
    uow.feature_flags.get_by_key = AsyncMock(return_value=None)
    uow.feature_flags.get_by_keys = AsyncMock(return_value={})
    uow.feature_flags.get_key_by_id = AsyncMock(return_value=None)

    uow.metrics = MagicMock()
    uow.metrics.get_by_id = AsyncMock(return_value=None)
    uow.metrics.ensure_exists = AsyncMock(return_value=None)

    uow.guardrails = MagicMock()
    uow.guardrails.get_active_by_ids = AsyncMock(return_value=[])
    uow.guardrails.ensure_active = AsyncMock(return_value=None)

    uow.decisions = MagicMock()
    uow.decisions.save = AsyncMock(return_value=None)
    uow.decisions.get_latest_by_subject = AsyncMock(return_value=None)
    uow.decisions.count_active_participations = AsyncMock(return_value=0)
    uow.decisions.count_recent_participations = AsyncMock(return_value=0)
    uow.decisions.get_active_assignments = AsyncMock(return_value={})

    return uow


def mock_experiment_revision_service(*, can_create: bool = True) -> MagicMock:
    svc = MagicMock()
    svc.can_create_new_revision = AsyncMock(return_value=can_create)
    return svc


def mock_feature_flag_on_uow(
    uow: MagicMock,
    flag_key: str = "test_flag",
) -> MagicMock:
    from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType

    flag = MagicMock(spec=FeatureFlag)
    flag.id = FeatureFlagId(uuid7())
    flag.key = flag_key
    flag.value_type = FlagValueType.STRING
    flag.is_archived = False
    uow.feature_flags.get_by_key = AsyncMock(return_value=flag)
    uow.feature_flags.get_by_id = AsyncMock(return_value=flag)
    uow.feature_flags.get_key_by_id = AsyncMock(return_value=flag_key)
    return flag
