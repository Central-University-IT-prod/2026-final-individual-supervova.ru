from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from dirty_equals import IsUUID
from uuid6 import uuid7

from src.application.commands.decision.make_decision.dto import MakeDecisionInput
from src.application.commands.decision.make_decision.handler import MakeDecisionUseCase
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.experiment.value_objects.experiment.variant import Variant
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from tests.unit.application.fixtures import (
    mock_decision_cache,
)
from tests.unit.application.fixtures.decision_fixtures import (
    make_active_revision,
    make_decision,
    make_domain_assignment,
    make_flag,
    mock_uow_with_decisions,
)

pytestmark = pytest.mark.asyncio


def _dto(
    subject_id: str = "user_1",
    flag_keys: list[str] | None = None,
    attributes: dict | None = None,
) -> MakeDecisionInput:
    return MakeDecisionInput(
        subject_id=subject_id,
        flag_keys=flag_keys or ["feat_flag"],
        attributes=attributes or {},
    )


def _usecase(
    *,
    flags=None,
    revisions=None,
    active_count: int = 0,
    recent_count: int = 0,
    active_assignments=None,
    latest_decision=None,
    uow=None,
    targeting_rule_parser=None,
) -> MakeDecisionUseCase:
    if uow is None:
        uow = mock_uow_with_decisions(
            latest_decision=latest_decision,
            active_count=active_count,
            recent_count=recent_count,
            active_assignments=active_assignments,
            flags=flags,
            revisions=revisions,
        )
    if targeting_rule_parser is None:
        targeting_rule_parser = MagicMock()
    return MakeDecisionUseCase(
        uow=uow,
        decision_cache=mock_decision_cache(),
        decision_log_writer=AsyncMock(),
        targeting_rule_parser=targeting_rule_parser,
    )


class TestBasicDecision:
    async def test_returns_default_when_no_active_experiment(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[])

        result = await usecase.execute(_dto(flag_keys=["feat_flag"]))

        assert len(result.flags) == 1
        flag_result = result.flags[0]
        assert flag_result.flag_key == "feat_flag"
        assert flag_result.value == "off"
        assert flag_result.experiment_id is None
        assert flag_result.is_experiment_applied is False

    async def test_assigns_experiment_when_active_revision_exists(self) -> None:

        flag = make_flag("feat_flag", default_value="off")
        exp_id = ExperimentId(uuid7())
        revision = make_active_revision(flag_key="feat_flag", experiment_id=exp_id)
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision])

        result = await usecase.execute(_dto(flag_keys=["feat_flag"]))

        flag_result = result.flags[0]
        assert flag_result.is_experiment_applied is True
        assert flag_result.experiment_id == exp_id.value

    async def test_subject_id_echoed_in_output(self) -> None:
        flag = make_flag("feat_flag")
        usecase = _usecase(flags={"feat_flag": flag})

        result = await usecase.execute(_dto(subject_id="alice_42", flag_keys=["feat_flag"]))

        assert result.subject_id == "alice_42"

    async def test_decision_id_is_uuid(self) -> None:
        flag = make_flag("feat_flag")
        usecase = _usecase(flags={"feat_flag": flag})

        result = await usecase.execute(_dto())

        assert result.decision_id == IsUUID()

    async def test_saves_decision_and_commits(self) -> None:
        flag = make_flag("feat_flag")
        uow = mock_uow_with_decisions(flags={"feat_flag": flag})
        usecase = MakeDecisionUseCase(
            uow=uow,
            decision_cache=mock_decision_cache(),
            decision_log_writer=AsyncMock(),
            targeting_rule_parser=MagicMock(),
        )

        await usecase.execute(_dto())

        uow.decisions.save.assert_awaited_once()
        uow.commit.assert_awaited_once()

    async def test_multiple_flags_all_returned(self) -> None:
        flags = {
            "feat_alpha": make_flag("feat_alpha", default_value="a"),
            "feat_beta": make_flag("feat_beta", default_value="b"),
        }
        usecase = _usecase(flags=flags, revisions=[])

        result = await usecase.execute(_dto(flag_keys=["feat_alpha", "feat_beta"]))

        flag_keys_in_result = {r.flag_key for r in result.flags}
        assert flag_keys_in_result == {"feat_alpha", "feat_beta"}
        assert all(not r.is_experiment_applied for r in result.flags)


class TestTargetingRule:
    @staticmethod
    def _targeting(*, passes: bool) -> tuple[MagicMock, MagicMock]:
        rule = MagicMock()
        rule.raw = "mocked_rule"

        parsed_rule = MagicMock()
        parsed_rule.term.calculate = MagicMock(return_value=passes)

        parser = MagicMock()
        parser.parse = MagicMock(return_value=parsed_rule)

        return rule, parser

    async def test_failing_targeting_rule_returns_default(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        rule, parser = self._targeting(passes=False)
        revision = make_active_revision(
            flag_key="feat_flag",
            targeting_rule=rule,
        )
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision], targeting_rule_parser=parser)

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is False
        assert result.flags[0].value == "off"

    async def test_passing_targeting_rule_assigns_experiment(self) -> None:
        flag = make_flag("feat_flag")
        rule, parser = self._targeting(passes=True)
        revision = make_active_revision(
            flag_key="feat_flag",
            targeting_rule=rule,
        )
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision], targeting_rule_parser=parser)

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is True

    async def test_no_targeting_rule_always_assigns(self) -> None:
        flag = make_flag("feat_flag")
        revision = make_active_revision(flag_key="feat_flag", targeting_rule=None)
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision])

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is True

    async def test_targeting_rule_receives_subject_attributes(self) -> None:
        flag = make_flag("feat_flag")
        rule, parser = self._targeting(passes=True)
        revision = make_active_revision(flag_key="feat_flag", targeting_rule=rule)
        attributes = {"country": "US", "plan": "pro"}
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision], targeting_rule_parser=parser)

        await usecase.execute(_dto(attributes=attributes))

        parsed_rule = parser.parse.return_value
        parsed_rule.term.calculate.assert_called_once_with(attributes)

    async def test_targeting_failure_does_not_affect_other_flags(self) -> None:
        flags = {
            "feat_targeted": make_flag("feat_targeted", default_value="off"),
            "feat_free": make_flag("feat_free", default_value="off"),
        }
        rule, parser = self._targeting(passes=False)
        revisions = [
            make_active_revision("feat_targeted", targeting_rule=rule),
            make_active_revision("feat_free", targeting_rule=None),
        ]
        usecase = _usecase(flags=flags, revisions=revisions, targeting_rule_parser=parser)

        result = await usecase.execute(_dto(flag_keys=["feat_targeted", "feat_free"]))

        by_key = {r.flag_key: r for r in result.flags}
        assert by_key["feat_targeted"].is_experiment_applied is False
        assert by_key["feat_free"].is_experiment_applied is True


class TestParticipationCap:
    async def test_max_concurrent_reached_blocks_new_experiment(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        revision = make_active_revision(flag_key="feat_flag")
        usecase = _usecase(
            flags={"feat_flag": flag},
            revisions=[revision],
            active_count=3,
        )

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is False
        assert result.flags[0].value == "off"

    async def test_one_remaining_slot_assigns_only_one(self) -> None:
        flags = {f"feat_{i}": make_flag(f"feat_{i}", default_value="off") for i in range(3)}
        revisions = [make_active_revision(flag_key=f"feat_{i}") for i in range(3)]
        usecase = _usecase(
            flags=flags,
            revisions=revisions,
            active_count=2,
        )

        result = await usecase.execute(_dto(flag_keys=[f"feat_{i}" for i in range(3)]))

        assigned = [r for r in result.flags if r.is_experiment_applied]
        assert len(assigned) == 1

    async def test_cooldown_blocks_all_experiments(self) -> None:
        flag = make_flag("feat_flag")
        revision = make_active_revision(flag_key="feat_flag")
        usecase = _usecase(
            flags={"feat_flag": flag},
            revisions=[revision],
            active_count=0,
            recent_count=5,
        )

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is False

    async def test_below_cooldown_threshold_still_assigns(self) -> None:
        flag = make_flag("feat_flag")
        revision = make_active_revision(flag_key="feat_flag")
        usecase = _usecase(
            flags={"feat_flag": flag},
            revisions=[revision],
            active_count=0,
            recent_count=4,
        )

        result = await usecase.execute(_dto())

        assert result.flags[0].is_experiment_applied is True

    async def test_excess_candidates_over_cap_get_defaults(self) -> None:
        flags = {f"feat_{i}": make_flag(f"feat_{i}", default_value="off") for i in range(4)}
        revisions = [make_active_revision(flag_key=f"feat_{i}") for i in range(4)]
        usecase = _usecase(
            flags=flags,
            revisions=revisions,
            active_count=0,
        )

        result = await usecase.execute(_dto(flag_keys=[f"feat_{i}" for i in range(4)]))

        assigned = [r for r in result.flags if r.is_experiment_applied]
        not_assigned = [r for r in result.flags if not r.is_experiment_applied]
        assert len(assigned) == 3
        assert len(not_assigned) == 1
        assert not_assigned[0].value == "off"


class TestDeduplication:
    async def test_same_experiment_assignments_returns_existing_decision(self) -> None:
        exp_id = ExperimentId(uuid7())
        flag = make_flag("feat_flag")
        existing = make_decision(
            subject_id="user_1",
            flag_results=[
                FlagDecisionResult(
                    feature_flag_id=flag.id,
                    value="on",
                    experiment_id=exp_id,
                )
            ],
        )
        revision = make_active_revision(flag_key="feat_flag", experiment_id=exp_id)
        uow = mock_uow_with_decisions(
            latest_decision=existing,
            flags={"feat_flag": flag},
            revisions=[revision],
        )
        usecase = MakeDecisionUseCase(
            uow=uow,
            decision_cache=mock_decision_cache(),
            decision_log_writer=AsyncMock(),
            targeting_rule_parser=MagicMock(),
        )

        result = await usecase.execute(_dto(flag_keys=["feat_flag"]))

        assert result.decision_id == existing.id.value
        uow.decisions.save.assert_not_awaited()
        uow.commit.assert_not_awaited()

    async def test_different_flag_set_creates_new_decision(self) -> None:
        other_flag_id = FeatureFlagId(uuid7())
        existing = make_decision(
            flag_results=[
                FlagDecisionResult(
                    feature_flag_id=other_flag_id,
                    value="off",
                )
            ],
        )
        flag = make_flag("feat_new", default_value="off")
        uow = mock_uow_with_decisions(
            latest_decision=existing,
            flags={"feat_new": flag},
            revisions=[],
        )
        usecase = MakeDecisionUseCase(
            uow=uow,
            decision_cache=mock_decision_cache(),
            decision_log_writer=AsyncMock(),
            targeting_rule_parser=MagicMock(),
        )

        result = await usecase.execute(_dto(flag_keys=["feat_new"]))

        assert result.decision_id != existing.id.value
        uow.decisions.save.assert_awaited_once()

    async def test_changed_experiment_assignment_creates_new_decision(self) -> None:
        exp_old = ExperimentId(uuid7())
        exp_new = ExperimentId(uuid7())
        flag = make_flag("feat_flag")
        existing = make_decision(
            flag_results=[
                FlagDecisionResult(
                    feature_flag_id=flag.id,
                    value="on",
                    experiment_id=exp_old,
                )
            ],
        )
        revision = make_active_revision(flag_key="feat_flag", experiment_id=exp_new)
        uow = mock_uow_with_decisions(
            latest_decision=existing,
            flags={"feat_flag": flag},
            revisions=[revision],
        )
        usecase = MakeDecisionUseCase(
            uow=uow,
            decision_cache=mock_decision_cache(),
            decision_log_writer=AsyncMock(),
            targeting_rule_parser=MagicMock(),
        )

        result = await usecase.execute(_dto())

        assert result.decision_id != existing.id.value
        uow.decisions.save.assert_awaited_once()

    async def test_no_previous_decision_always_creates_new(self) -> None:
        flag = make_flag("feat_flag")
        uow = mock_uow_with_decisions(latest_decision=None, flags={"feat_flag": flag})
        usecase = MakeDecisionUseCase(
            uow=uow,
            decision_cache=mock_decision_cache(),
            decision_log_writer=AsyncMock(),
            targeting_rule_parser=MagicMock(),
        )

        await usecase.execute(_dto())

        uow.decisions.save.assert_awaited_once()


class TestRollingBackDecision:
    async def test_rolling_back_experiment_returns_control_variant(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        control = Variant(name="control", value="ctrl_val", weight=Decimal("0.5"), is_control=True)
        treatment = Variant(name="treatment", value="treat_val", weight=Decimal("0.5"), is_control=False)
        revision = make_active_revision(
            flag_key="feat_flag",
            variants=[control, treatment],
            is_rolling_back=True,
        )
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision])

        result = await usecase.execute(_dto(flag_keys=["feat_flag"]))

        flag_result = result.flags[0]
        assert flag_result.is_experiment_applied is True
        assert flag_result.value == "ctrl_val"
        assert flag_result.variant_name == "control"

    async def test_not_rolling_back_uses_normal_selection(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        control = Variant(name="control", value="ctrl_val", weight=Decimal("0.5"), is_control=True)
        treatment = Variant(name="treatment", value="treat_val", weight=Decimal("0.5"), is_control=False)
        revision = make_active_revision(
            flag_key="feat_flag",
            variants=[control, treatment],
            is_rolling_back=False,
        )
        usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision])

        result = await usecase.execute(_dto(flag_keys=["feat_flag"]))

        flag_result = result.flags[0]
        assert flag_result.is_experiment_applied is True
        assert flag_result.value in {"ctrl_val", "treat_val"}

    async def test_rolling_back_is_deterministic(self) -> None:
        flag = make_flag("feat_flag", default_value="off")
        control = Variant(name="control", value="ctrl_val", weight=Decimal("0.3"), is_control=True)
        treatment = Variant(name="treatment", value="treat_val", weight=Decimal("0.7"), is_control=False)
        exp_id = ExperimentId(uuid7())

        results = []
        for subject in ["user_1", "user_2", "user_3", "user_99"]:
            revision = make_active_revision(
                flag_key="feat_flag",
                experiment_id=exp_id,
                variants=[control, treatment],
                is_rolling_back=True,
            )
            usecase = _usecase(flags={"feat_flag": flag}, revisions=[revision])
            result = await usecase.execute(_dto(subject_id=subject, flag_keys=["feat_flag"]))
            results.append(result.flags[0].value)

        assert all(v == "ctrl_val" for v in results)


class TestConflictInHandler:
    async def test_conflict_loser_gets_default_value(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        domain = make_domain_assignment(domain_id=domain_id, policy=ConflictPolicy.PRIORITY_TIERS)

        flag_a = make_flag("feat_high", default_value="default_high")
        flag_b = make_flag("feat_low", default_value="default_low")
        exp_a = ExperimentId(uuid7())
        exp_b = ExperimentId(uuid7())

        rev_a = make_active_revision("feat_high", experiment_id=exp_a, priority=10, conflict_domains=[domain])
        rev_b = make_active_revision("feat_low", experiment_id=exp_b, priority=1, conflict_domains=[domain])

        usecase = _usecase(
            flags={"feat_high": flag_a, "feat_low": flag_b},
            revisions=[rev_a, rev_b],
        )

        result = await usecase.execute(_dto(flag_keys=["feat_high", "feat_low"]))

        by_key = {r.flag_key: r for r in result.flags}
        assert by_key["feat_high"].is_experiment_applied is True
        assert by_key["feat_low"].is_experiment_applied is False
        assert by_key["feat_low"].value == "default_low"

    async def test_no_conflict_when_no_shared_domain(self) -> None:
        flags = {
            "feat_aaa": make_flag("feat_aaa"),
            "feat_bbb": make_flag("feat_bbb"),
        }
        revisions = [
            make_active_revision("feat_aaa"),
            make_active_revision("feat_bbb"),
        ]
        usecase = _usecase(flags=flags, revisions=revisions)

        result = await usecase.execute(_dto(flag_keys=["feat_aaa", "feat_bbb"]))

        assert all(r.is_experiment_applied for r in result.flags)

    async def test_sticky_user_stays_in_experiment_when_new_one_added(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        domain = make_domain_assignment(domain_id=domain_id, policy=ConflictPolicy.MUTUAL_EXCLUSION)

        flag_a = make_flag("feat_aone", default_value="off")
        flag_b = make_flag("feat_bone", default_value="off")
        exp_a_id = ExperimentId(uuid7())
        rev_a_id = RevisionId(uuid7())
        exp_b_id = ExperimentId(uuid7())

        rev_a = make_active_revision(
            "feat_aone",
            experiment_id=exp_a_id,
            revision_id=rev_a_id,
            conflict_domains=[domain],
        )
        rev_b = make_active_revision(
            "feat_bone",
            experiment_id=exp_b_id,
            conflict_domains=[domain],
        )

        usecase = _usecase(
            flags={"feat_aone": flag_a, "feat_bone": flag_b},
            revisions=[rev_a, rev_b],
            active_assignments={exp_a_id: rev_a_id},
        )

        result = await usecase.execute(_dto(flag_keys=["feat_aone", "feat_bone"]))

        by_key = {r.flag_key: r for r in result.flags}
        assert by_key["feat_aone"].is_experiment_applied is True
        assert by_key["feat_bone"].is_experiment_applied is False

    async def test_stickiness_drops_when_revision_changes(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        domain = make_domain_assignment(domain_id=domain_id, policy=ConflictPolicy.PRIORITY_TIERS)

        flag_a = make_flag("feat_alow", default_value="off")
        flag_b = make_flag("feat_bhigh", default_value="off")
        exp_a_id = ExperimentId(uuid7())
        old_rev_id = RevisionId(uuid7())
        new_rev_id = RevisionId(uuid7())
        exp_b_id = ExperimentId(uuid7())
        rev_b_id = RevisionId(uuid7())

        rev_a = make_active_revision(
            "feat_alow",
            experiment_id=exp_a_id,
            revision_id=new_rev_id,
            priority=1,
            conflict_domains=[domain],
        )
        rev_b = make_active_revision(
            "feat_bhigh",
            experiment_id=exp_b_id,
            revision_id=rev_b_id,
            priority=10,
            conflict_domains=[domain],
        )

        usecase = _usecase(
            flags={"feat_alow": flag_a, "feat_bhigh": flag_b},
            revisions=[rev_b, rev_a],
            active_assignments={exp_a_id: old_rev_id},
        )

        result = await usecase.execute(_dto(flag_keys=["feat_alow", "feat_bhigh"]))

        by_key = {r.flag_key: r for r in result.flags}
        assert by_key["feat_bhigh"].is_experiment_applied is True
        assert by_key["feat_alow"].is_experiment_applied is False
