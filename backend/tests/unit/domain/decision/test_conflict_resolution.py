from decimal import Decimal

from uuid6 import uuid7

from src.domain.conflict_domain.services import ConflictResolutionPolicy, ConflictResolutionResult
from src.domain.conflict_domain.value_objects.conflict_candidate import ConflictCandidate
from src.domain.conflict_domain.value_objects.conflict_domain_assignment import ConflictDomainAssignment
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from tests.unit.application.fixtures.decision_fixtures import make_conflict_candidate


def _resolve(
    candidates: list[ConflictCandidate],
    subject_id: str = "user_1",
    active_assignments: dict | None = None,
) -> ConflictResolutionResult:
    return ConflictResolutionPolicy.resolve(candidates, subject_id, active_assignments or {})


def _shared_candidates(policy: ConflictPolicy, n: int = 2) -> tuple[ConflictDomainId, list]:
    domain_id = ConflictDomainId(uuid7())
    assignment = ConflictDomainAssignment(domain_id=domain_id, policy=policy)
    candidates = [make_conflict_candidate(domain_assignments=(assignment,)) for _ in range(n)]
    return domain_id, candidates


class TestNoConflict:
    def test_single_candidate_always_wins(self) -> None:
        candidate = make_conflict_candidate()
        result = _resolve([candidate])

        assert candidate.experiment_id in result.winning_experiment_ids
        assert len(result.losing_experiment_ids) == 0

    def test_candidates_in_separate_domains_all_win(self) -> None:
        domain_x = ConflictDomainId(uuid7())
        domain_y = ConflictDomainId(uuid7())
        c1 = make_conflict_candidate(
            domain_assignments=(ConflictDomainAssignment(domain_x, ConflictPolicy.MUTUAL_EXCLUSION),)
        )
        c2 = make_conflict_candidate(
            domain_assignments=(ConflictDomainAssignment(domain_y, ConflictPolicy.MUTUAL_EXCLUSION),)
        )

        result = _resolve([c1, c2])

        assert c1.experiment_id in result.winning_experiment_ids
        assert c2.experiment_id in result.winning_experiment_ids
        assert len(result.losing_experiment_ids) == 0

    def test_candidates_with_no_domains_all_win(self) -> None:
        candidates = [make_conflict_candidate() for _ in range(5)]
        result = _resolve(candidates)

        assert {c.experiment_id for c in candidates} == result.winning_experiment_ids

    def test_empty_candidate_list_returns_empty_result(self) -> None:
        result = _resolve([])

        assert len(result.winning_experiment_ids) == 0
        assert len(result.losing_experiment_ids) == 0


class TestMutualExclusion:
    def test_exactly_one_winner_per_shared_domain(self) -> None:
        _, candidates = _shared_candidates(ConflictPolicy.MUTUAL_EXCLUSION, n=4)
        result = _resolve(candidates)

        assert len(result.winning_experiment_ids) == 1
        assert len(result.losing_experiment_ids) == 3

    def test_winner_is_deterministic_for_same_subject(self) -> None:
        _, candidates = _shared_candidates(ConflictPolicy.MUTUAL_EXCLUSION, n=5)

        results = [_resolve(candidates, subject_id="fixed_user") for _ in range(20)]

        first_winner = results[0].winning_experiment_ids
        assert all(r.winning_experiment_ids == first_winner for r in results)

    def test_different_subjects_can_yield_different_winners(self) -> None:
        _, candidates = _shared_candidates(ConflictPolicy.MUTUAL_EXCLUSION, n=5)

        winners = {next(iter(_resolve(candidates, subject_id=f"user_{i}").winning_experiment_ids)) for i in range(50)}

        assert len(winners) > 1

    def test_winning_and_losing_sets_are_disjoint(self) -> None:
        _, candidates = _shared_candidates(ConflictPolicy.MUTUAL_EXCLUSION, n=3)
        result = _resolve(candidates)

        assert result.winning_experiment_ids.isdisjoint(result.losing_experiment_ids)


class TestPriorityTiers:
    def _tiered_candidates(self, priorities: list[int]) -> list[ConflictCandidate]:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.PRIORITY_TIERS)
        return sorted(
            [make_conflict_candidate(priority=p, domain_assignments=(assignment,)) for p in priorities],
            key=lambda c: c.priority,
            reverse=True,
        )

    def test_highest_priority_candidate_wins(self) -> None:
        candidates = self._tiered_candidates([1, 5, 10])
        highest = candidates[0]

        result = _resolve(candidates)

        assert highest.experiment_id in result.winning_experiment_ids

    def test_lower_priority_candidates_lose(self) -> None:
        candidates = self._tiered_candidates([1, 5, 10])
        losers = candidates[1:]

        result = _resolve(candidates)

        for loser in losers:
            assert loser.experiment_id in result.losing_experiment_ids

    def test_all_ids_accounted_for(self) -> None:
        candidates = self._tiered_candidates([2, 4, 6, 8])
        result = _resolve(candidates)
        all_ids = {c.experiment_id for c in candidates}

        assert result.winning_experiment_ids | result.losing_experiment_ids == all_ids


class TestBidBased:
    def _bid_candidates(self, bids: list[Decimal | None]) -> list[ConflictCandidate]:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.BID_BASED)
        return [make_conflict_candidate(bid=bid, domain_assignments=(assignment,)) for bid in bids]

    def test_highest_bid_wins(self) -> None:
        candidates = self._bid_candidates([Decimal("5.00"), Decimal("10.00"), Decimal("3.00")])
        # index 1 has the highest bid

        result = _resolve(candidates)

        assert candidates[1].experiment_id in result.winning_experiment_ids

    def test_zero_bid_loses_to_any_positive_bid(self) -> None:
        candidates = self._bid_candidates([Decimal(0), Decimal("0.01")])

        result = _resolve(candidates)

        assert candidates[1].experiment_id in result.winning_experiment_ids
        assert candidates[0].experiment_id in result.losing_experiment_ids

    def test_none_bid_treated_as_zero(self) -> None:
        candidates = self._bid_candidates([None, Decimal("0.01")])

        result = _resolve(candidates)

        assert candidates[1].experiment_id in result.winning_experiment_ids
        assert candidates[0].experiment_id in result.losing_experiment_ids

    def test_equal_bids_first_in_list_wins(self) -> None:
        candidates = self._bid_candidates([Decimal("5.00"), Decimal("5.00")])

        result = _resolve(candidates)

        assert candidates[0].experiment_id in result.winning_experiment_ids
        assert candidates[1].experiment_id in result.losing_experiment_ids


class TestStickiness:
    def test_existing_assignment_wins_over_priority(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.PRIORITY_TIERS)

        exp_a = ExperimentId(uuid7())
        rev_a = RevisionId(uuid7())
        exp_b = ExperimentId(uuid7())
        rev_b = RevisionId(uuid7())

        candidate_b = make_conflict_candidate(
            experiment_id=exp_b, revision_id=rev_b, priority=10, domain_assignments=(assignment,)
        )
        candidate_a = make_conflict_candidate(
            experiment_id=exp_a, revision_id=rev_a, priority=1, domain_assignments=(assignment,)
        )
        candidates = [candidate_b, candidate_a]

        result = _resolve(candidates, active_assignments={exp_a: rev_a})

        assert exp_a in result.winning_experiment_ids
        assert exp_b in result.losing_experiment_ids

    def test_existing_assignment_wins_over_higher_bid(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.BID_BASED)

        exp_a = ExperimentId(uuid7())
        rev_a = RevisionId(uuid7())
        exp_b = ExperimentId(uuid7())
        rev_b = RevisionId(uuid7())

        candidate_a = make_conflict_candidate(
            experiment_id=exp_a, revision_id=rev_a, bid=Decimal("1.00"), domain_assignments=(assignment,)
        )
        candidate_b = make_conflict_candidate(
            experiment_id=exp_b, revision_id=rev_b, bid=Decimal("999.00"), domain_assignments=(assignment,)
        )

        result = _resolve([candidate_a, candidate_b], active_assignments={exp_a: rev_a})

        assert exp_a in result.winning_experiment_ids
        assert exp_b in result.losing_experiment_ids

    def test_stickiness_does_not_apply_when_revision_changed(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.PRIORITY_TIERS)

        exp_a = ExperimentId(uuid7())
        old_rev = RevisionId(uuid7())
        new_rev = RevisionId(uuid7())  # A now has a different revision
        exp_b = ExperimentId(uuid7())
        rev_b = RevisionId(uuid7())

        # B has higher priority; without stickiness it wins
        candidate_b = make_conflict_candidate(
            experiment_id=exp_b, revision_id=rev_b, priority=10, domain_assignments=(assignment,)
        )
        candidate_a = make_conflict_candidate(
            experiment_id=exp_a, revision_id=new_rev, priority=1, domain_assignments=(assignment,)
        )

        # User's stored assignment points to the OLD revision of A
        result = _resolve([candidate_b, candidate_a], active_assignments={exp_a: old_rev})

        assert exp_b in result.winning_experiment_ids
        assert exp_a in result.losing_experiment_ids

    def test_second_visit_same_revision_remains_sticky(self) -> None:
        domain_id = ConflictDomainId(uuid7())
        assignment = ConflictDomainAssignment(domain_id=domain_id, policy=ConflictPolicy.MUTUAL_EXCLUSION)

        exp_a = ExperimentId(uuid7())
        rev_a = RevisionId(uuid7())
        exp_b = ExperimentId(uuid7())
        rev_b = RevisionId(uuid7())

        candidate_a = make_conflict_candidate(experiment_id=exp_a, revision_id=rev_a, domain_assignments=(assignment,))
        candidate_b = make_conflict_candidate(experiment_id=exp_b, revision_id=rev_b, domain_assignments=(assignment,))

        # Simulate two identical requests from the same user
        result_first = _resolve([candidate_a, candidate_b], active_assignments={exp_a: rev_a})
        result_second = _resolve([candidate_a, candidate_b], active_assignments={exp_a: rev_a})

        assert result_first.winning_experiment_ids == result_second.winning_experiment_ids
        assert exp_a in result_first.winning_experiment_ids
