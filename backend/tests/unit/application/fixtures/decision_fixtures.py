from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.conflict_domain.value_objects.conflict_candidate import ConflictCandidate
from src.domain.conflict_domain.value_objects.conflict_domain_assignment import ConflictDomainAssignment
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.decision.entities import Decision
from src.domain.decision.value_objects.decision_id import DecisionId
from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
from src.domain.decision.value_objects.subject_context import SubjectContext
from src.domain.experiment.repository.revision import ActiveRevisionData
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.experiment.value_objects.experiment.variant import Variant
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects import FeatureFlagId, FlagValueType
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_variant(
    name: str = "control",
    value: str = "on",
    weight: Decimal = Decimal("1.0"),
    *,
    is_control: bool = True,
) -> Variant:
    return Variant(name=name, value=value, weight=weight, is_control=is_control)


def make_flag(flag_key: str = "feat_flag", default_value: str = "off") -> FeatureFlag:
    return FeatureFlag(
        id=FeatureFlagId(uuid7()),
        key=flag_key,
        value_type=FlagValueType.STRING,
        default_value=default_value,
        owner_id=UserId(uuid7()),
    )


def make_active_revision(
    flag_key: str = "feat_flag",
    experiment_id: ExperimentId | None = None,
    revision_id: RevisionId | None = None,
    variants: list[Variant] | None = None,
    targeting_rule=None,
    priority: int = 0,
    bid: Decimal | None = None,
    conflict_domains: list[ConflictDomainAssignment] | None = None,
    *,
    is_rolling_back: bool = False,
    audience_share: int = 100,
) -> ActiveRevisionData:
    return ActiveRevisionData(
        flag_key=flag_key,
        experiment_id=experiment_id or ExperimentId(uuid7()),
        revision_id=revision_id or RevisionId(uuid7()),
        variants=variants or [make_variant()],
        targeting_rule=targeting_rule,
        priority=priority,
        bid=bid,
        conflict_domains=conflict_domains or [],
        is_rolling_back=is_rolling_back,
        audience_share=audience_share,
    )


def make_conflict_candidate(
    experiment_id: ExperimentId | None = None,
    revision_id: RevisionId | None = None,
    priority: int = 0,
    bid: Decimal | None = None,
    domain_assignments: tuple[ConflictDomainAssignment, ...] = (),
) -> ConflictCandidate:
    return ConflictCandidate(
        experiment_id=experiment_id or ExperimentId(uuid7()),
        revision_id=revision_id or RevisionId(uuid7()),
        priority=priority,
        bid=bid,
        domain_assignments=domain_assignments,
    )


def make_domain_assignment(
    domain_id: ConflictDomainId | None = None,
    policy: ConflictPolicy = ConflictPolicy.MUTUAL_EXCLUSION,
) -> ConflictDomainAssignment:
    return ConflictDomainAssignment(
        domain_id=domain_id or ConflictDomainId(uuid7()),
        policy=policy,
    )


def make_decision(
    subject_id: str = "user_1",
    flag_results: list[FlagDecisionResult] | None = None,
) -> Decision:
    return Decision(
        id=DecisionId(uuid7()),
        subject=SubjectContext(subject_id=subject_id, attributes={}),
        flag_results=flag_results or [],
    )


def mock_uow_with_decisions(
    latest_decision: Decision | None = None,
    active_count: int = 0,
    recent_count: int = 0,
    active_assignments: dict | None = None,
    flags: dict[str, FeatureFlag] | None = None,
    revisions: list[ActiveRevisionData] | None = None,
) -> MagicMock:
    uow = mock_uow()
    uow.decisions = MagicMock()
    uow.decisions.save = AsyncMock(return_value=None)
    uow.decisions.get_latest_by_subject = AsyncMock(return_value=latest_decision)
    uow.decisions.count_active_participations = AsyncMock(return_value=active_count)
    uow.decisions.count_recent_participations = AsyncMock(return_value=recent_count)
    uow.decisions.get_active_assignments = AsyncMock(return_value=active_assignments or {})
    uow.decisions.get_by_experiment_id = AsyncMock(return_value=[])

    uow.feature_flags = MagicMock()
    uow.feature_flags.get_by_keys = AsyncMock(return_value=flags or {})

    uow.experiment_revisions = MagicMock()
    uow.experiment_revisions.get_active_by_flag_keys = AsyncMock(return_value=revisions or [])

    return uow
