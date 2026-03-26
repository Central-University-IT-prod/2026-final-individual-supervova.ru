from __future__ import annotations

import hashlib
from collections import defaultdict
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_candidate import ConflictCandidate
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.experiment.value_objects.experiment.revision_id import RevisionId


class ConflictResolutionResult(NamedTuple):
    winning_experiment_ids: set[ExperimentId]
    losing_experiment_ids: set[ExperimentId]
    winner_policies: dict[ExperimentId, ConflictPolicy]
    loser_policies: dict[ExperimentId, ConflictPolicy]


class ConflictResolutionPolicy:
    @staticmethod
    def resolve(
        candidates: list[ConflictCandidate],
        subject_id: str,
        active_assignments: dict[ExperimentId, RevisionId],
    ) -> ConflictResolutionResult:
        domain_to_candidates: defaultdict[ConflictDomainId, list[ConflictCandidate]] = defaultdict(list)
        for candidate in candidates:
            for assignment in candidate.domain_assignments:
                domain_to_candidates[assignment.domain_id].append(candidate)

        losing_experiment_ids: set[ExperimentId] = set()
        winner_policies: dict[ExperimentId, ConflictPolicy] = {}
        loser_policies: dict[ExperimentId, ConflictPolicy] = {}

        for domain_id, domain_candidates in domain_to_candidates.items():
            if len(domain_candidates) <= 1:
                continue
            policy = next(
                assignment.policy
                for assignment in domain_candidates[0].domain_assignments
                if assignment.domain_id == domain_id
            )
            winner = ConflictResolutionPolicy._pick_winner(
                domain_candidates, policy, subject_id, domain_id, active_assignments
            )
            winner_policies[winner.experiment_id] = policy
            for candidate in domain_candidates:
                if candidate.experiment_id != winner.experiment_id:
                    losing_experiment_ids.add(candidate.experiment_id)
                    loser_policies[candidate.experiment_id] = policy

        all_experiment_ids = {candidate.experiment_id for candidate in candidates}
        winning_experiment_ids = all_experiment_ids - losing_experiment_ids
        return ConflictResolutionResult(
            winning_experiment_ids=winning_experiment_ids,
            losing_experiment_ids=losing_experiment_ids,
            winner_policies=winner_policies,
            loser_policies=loser_policies,
        )

    @staticmethod
    def _pick_winner(
        domain_candidates: list[ConflictCandidate],
        policy: ConflictPolicy,
        subject_id: str,
        domain_id: ConflictDomainId,
        active_assignments: dict[ExperimentId, RevisionId],
    ) -> ConflictCandidate:
        sticky_candidate = ConflictResolutionPolicy._find_sticky(domain_candidates, active_assignments)
        if sticky_candidate is not None:
            return sticky_candidate

        if policy == ConflictPolicy.MUTUAL_EXCLUSION:
            hash_input = f"{subject_id}:{domain_id.value!s}"
            position = int.from_bytes(hashlib.sha256(hash_input.encode()).digest()[:4], "big") % len(domain_candidates)
            return domain_candidates[position]

        if policy == ConflictPolicy.BID_BASED:
            highest_bid = max(candidate.bid or Decimal(0) for candidate in domain_candidates)
            # TODO: sort by created_at asc
            return next(candidate for candidate in domain_candidates if (candidate.bid or Decimal(0)) == highest_bid)

        # TODO: do not depend on the order of candidates, sort by myself
        return domain_candidates[0]

    @staticmethod
    def _find_sticky(
        domain_candidates: list[ConflictCandidate],
        active_assignments: dict[ExperimentId, RevisionId],
    ) -> ConflictCandidate | None:
        for candidate in domain_candidates:
            if active_assignments.get(candidate.experiment_id) == candidate.revision_id:
                return candidate
        return None
