from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, NamedTuple

from uuid6 import uuid7

from src.application.commands.decision.make_decision.mapper import decision_to_output
from src.domain.conflict_domain.services import ConflictResolutionPolicy
from src.domain.conflict_domain.value_objects.conflict_candidate import ConflictCandidate
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.decision.entities import Decision
from src.domain.decision.policies import ParticipationPolicy
from src.domain.decision.services import VariantSelector
from src.domain.decision.value_objects.decision_id import DecisionId
from src.domain.decision.value_objects.decision_status import DecisionStatus
from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
from src.domain.decision.value_objects.subject_context import SubjectContext

if TYPE_CHECKING:
    from src.application.commands.decision.make_decision.dto import (
        MakeDecisionInput,
        MakeDecisionOutput,
    )
    from src.application.interfaces.targeting import TargetingRuleParser
    from src.application.interfaces.uow import UnitOfWork
    from src.application.ports.decision_cache import DecisionCache
    from src.application.ports.decision_log_writer import DecisionLogWriter
    from src.domain.experiment.repository.revision import ActiveRevisionData
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
    from src.domain.feature_flag.entities import FeatureFlag
    from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId


_POLICY_TO_WIN_STATUS: dict[ConflictPolicy, DecisionStatus] = {
    ConflictPolicy.MUTUAL_EXCLUSION: DecisionStatus.WIN_MUTUAL,
    ConflictPolicy.PRIORITY_TIERS: DecisionStatus.WIN_PRIORITY,
    ConflictPolicy.BID_BASED: DecisionStatus.WIN_BID,
}

_POLICY_TO_LOST_STATUS: dict[ConflictPolicy, DecisionStatus] = {
    ConflictPolicy.MUTUAL_EXCLUSION: DecisionStatus.MUTUAL_CONFLICT_LOST,
    ConflictPolicy.PRIORITY_TIERS: DecisionStatus.PRIORITY_CONFLICT_LOST,
    ConflictPolicy.BID_BASED: DecisionStatus.BID_CONFLICT_LOST,
}


def _to_win_status(policy: ConflictPolicy | None) -> DecisionStatus:
    if policy is None:
        return DecisionStatus.APPLIED
    return _POLICY_TO_WIN_STATUS.get(policy, DecisionStatus.APPLIED)


def _to_lost_status(policy: ConflictPolicy | None) -> DecisionStatus:
    if policy is None:
        return DecisionStatus.APPLIED
    return _POLICY_TO_LOST_STATUS.get(policy, DecisionStatus.APPLIED)


class TargetingResult(NamedTuple):
    flag_defaults: list[FlagDecisionResult]
    experiment_candidates: list[ActiveRevisionData]


class MakeDecisionUseCase:
    _participation_policy = ParticipationPolicy()

    def __init__(
        self,
        uow: UnitOfWork,
        decision_cache: DecisionCache,
        decision_log_writer: DecisionLogWriter,
        targeting_rule_parser: TargetingRuleParser,
    ) -> None:
        self._uow = uow
        self._decision_cache = decision_cache
        self._decision_log_writer = decision_log_writer
        self._targeting_rule_parser = targeting_rule_parser

    async def execute(self, dto: MakeDecisionInput) -> MakeDecisionOutput:
        async with self._uow as uow:
            flags = await uow.feature_flags.get_by_keys(dto.flag_keys)
            subject = SubjectContext(subject_id=dto.subject_id, attributes=dto.attributes)
            flag_id_to_key = {flag.id: key for key, flag in flags.items()}

            active_revisions = await uow.experiment_revisions.get_active_by_flag_keys(list(flags.keys()))
            active_assignments: dict[ExperimentId, RevisionId] = await uow.decisions.get_active_assignments(
                dto.subject_id
            )

            targeting = self._evaluate_targeting(dto.subject_id, dto.attributes, flags, active_revisions)

            conflict_candidates = [
                self._to_conflict_candidate(revision) for revision in targeting.experiment_candidates
            ]
            conflict_resolution = ConflictResolutionPolicy.resolve(
                conflict_candidates, dto.subject_id, active_assignments
            )
            conflict_winners = [
                revision
                for revision in targeting.experiment_candidates
                if revision.experiment_id in conflict_resolution.winning_experiment_ids
            ]
            conflict_losers = [
                revision
                for revision in targeting.experiment_candidates
                if revision.experiment_id in conflict_resolution.losing_experiment_ids
            ]

            allowed_slot_count = await self._get_allowed_slots(uow, dto.subject_id)
            experiment_winners = conflict_winners[:allowed_slot_count]
            participation_losers = conflict_winners[allowed_slot_count:]

            latest_decision = await uow.decisions.get_latest_by_subject(dto.subject_id)
            if latest_decision is not None and self._is_duplicate_decision(latest_decision, flags, experiment_winners):
                return decision_to_output(latest_decision, flag_id_to_key)

            flag_results = (
                targeting.flag_defaults
                + self._assign_variants(experiment_winners, dto.subject_id, flags, conflict_resolution.winner_policies)
                + self._to_skipped(conflict_losers, flags, conflict_resolution.loser_policies)
                + self._to_defaults(participation_losers, flags)
            )

            decision = Decision(id=DecisionId(value=uuid7()), subject=subject, flag_results=flag_results)
            await uow.decisions.save(decision)
            await uow.commit()

        await self._decision_log_writer.log_decision(decision)
        await self._decision_cache.add_decision(
            subject_id=dto.subject_id,
            decision_id=decision.id.value,
        )

        return decision_to_output(decision, flag_id_to_key)

    @staticmethod
    def _to_conflict_candidate(revision: ActiveRevisionData) -> ConflictCandidate:
        return ConflictCandidate(
            experiment_id=revision.experiment_id,
            revision_id=revision.revision_id,
            priority=revision.priority,
            bid=revision.bid,
            domain_assignments=tuple(revision.conflict_domains),
        )

    @staticmethod
    def _assign_variants(
        experiment_winners: list[ActiveRevisionData],
        subject_id: str,
        flags: dict[str, FeatureFlag],
        winner_policies: dict[ExperimentId, ConflictPolicy],
    ) -> list[FlagDecisionResult]:
        flag_results: list[FlagDecisionResult] = []
        for revision in experiment_winners:
            flag = flags[revision.flag_key]
            if revision.is_rolling_back:
                selected_variant = next(v for v in revision.variants if v.is_control)
            else:
                selected_variant = VariantSelector.select(revision.variants, subject_id, revision.experiment_id)
            status = _to_win_status(winner_policies.get(revision.experiment_id))
            flag_results.append(
                FlagDecisionResult(
                    feature_flag_id=flag.id,
                    value=selected_variant.value,
                    experiment_id=revision.experiment_id,
                    variant=selected_variant,
                    status=status,
                )
            )
        return flag_results

    @staticmethod
    def _to_skipped(
        losing_revisions: list[ActiveRevisionData],
        flags: dict[str, FeatureFlag],
        loser_policies: dict[ExperimentId, ConflictPolicy],
    ) -> list[FlagDecisionResult]:
        return [
            FlagDecisionResult(
                feature_flag_id=flags[revision.flag_key].id,
                value=flags[revision.flag_key].default_value,
                experiment_id=revision.experiment_id,
                status=_to_lost_status(loser_policies.get(revision.experiment_id)),
            )
            for revision in losing_revisions
        ]

    @staticmethod
    def _to_defaults(
        losing_revisions: list[ActiveRevisionData],
        flags: dict[str, FeatureFlag],
    ) -> list[FlagDecisionResult]:
        return [
            FlagDecisionResult(
                feature_flag_id=flags[revision.flag_key].id,
                value=flags[revision.flag_key].default_value,
            )
            for revision in losing_revisions
        ]

    @staticmethod
    def _is_duplicate_decision(
        existing_decision: Decision,
        flags: dict[str, FeatureFlag],
        experiment_winners: list[ActiveRevisionData],
    ) -> bool:
        existing_flag_ids = {result.feature_flag_id for result in existing_decision.flag_results}
        requested_flag_ids: set[FeatureFlagId] = {flag.id for flag in flags.values()}
        if existing_flag_ids != requested_flag_ids:
            return False
        existing_experiment_ids: set[ExperimentId] = {
            result.experiment_id for result in existing_decision.flag_results if result.experiment_id is not None
        }
        current_experiment_ids: set[ExperimentId] = {revision.experiment_id for revision in experiment_winners}
        return existing_experiment_ids == current_experiment_ids

    def _evaluate_targeting(
        self,
        subject_id: str,
        attributes: dict[str, Any],
        flags: dict[str, FeatureFlag],
        active_revisions: list[ActiveRevisionData],
    ) -> TargetingResult:
        active_flag_keys = {revision.flag_key for revision in active_revisions}

        flags_without_experiment = [
            FlagDecisionResult(feature_flag_id=flag.id, value=flag.default_value)
            for flag_key, flag in flags.items()
            if flag_key not in active_flag_keys
        ]

        experiment_candidates: list[ActiveRevisionData] = []
        targeting_fallbacks: list[FlagDecisionResult] = []
        for revision in active_revisions:
            flag = flags.get(revision.flag_key)
            if flag is None:
                continue

            if not VariantSelector.is_in_audience(subject_id, revision.experiment_id, revision.audience_share):
                targeting_fallbacks.append(FlagDecisionResult(feature_flag_id=flag.id, value=flag.default_value))
                continue

            if revision.targeting_rule is not None and revision.targeting_rule.raw:
                try:
                    parsed_rule = self._targeting_rule_parser.parse(revision.targeting_rule.raw)
                    if not parsed_rule.term.calculate(attributes):
                        targeting_fallbacks.append(
                            FlagDecisionResult(feature_flag_id=flag.id, value=flag.default_value)
                        )
                        continue
                except Exception:
                    targeting_fallbacks.append(FlagDecisionResult(feature_flag_id=flag.id, value=flag.default_value))
                    continue

            experiment_candidates.append(revision)

        return TargetingResult(
            flag_defaults=flags_without_experiment + targeting_fallbacks,
            experiment_candidates=experiment_candidates,
        )

    async def _get_allowed_slots(self, uow: UnitOfWork, subject_id: str) -> int:
        active_experiment_count = await uow.decisions.count_active_participations(subject_id)
        cooldown_window_start = datetime.now(UTC) - timedelta(days=self._participation_policy.COOLDOWN_WINDOW_DAYS)
        recent_participation_count = await uow.decisions.count_recent_participations(
            subject_id=subject_id, since=cooldown_window_start
        )
        return self._participation_policy.get_allowed_slots(
            active_experiment_count=active_experiment_count,
            recent_participation_count=recent_participation_count,
        )
