from hypothesis import given
from hypothesis import strategies as st

from src.domain.decision.policies import ParticipationPolicy

_POLICY = ParticipationPolicy()
_MAX = ParticipationPolicy.MAX_CONCURRENT
_COOLDOWN = ParticipationPolicy.COOLDOWN_THRESHOLD


class TestCooldownBoundary:
    def test_exactly_at_threshold_triggers_cooldown(self) -> None:
        assert _POLICY.is_in_cooldown(_COOLDOWN) is True

    def test_one_below_threshold_no_cooldown(self) -> None:
        assert _POLICY.is_in_cooldown(_COOLDOWN - 1) is False

    def test_zero_participations_no_cooldown(self) -> None:
        assert _POLICY.is_in_cooldown(0) is False

    @given(recent=st.integers(min_value=_COOLDOWN, max_value=100))
    def test_at_or_above_threshold_always_in_cooldown(self, recent: int) -> None:
        assert _POLICY.is_in_cooldown(recent) is True

    @given(recent=st.integers(min_value=0, max_value=_COOLDOWN - 1))
    def test_below_threshold_never_in_cooldown(self, recent: int) -> None:
        assert _POLICY.is_in_cooldown(recent) is False


class TestRemainingSlots:
    def test_no_active_experiments_returns_max(self) -> None:
        assert _POLICY.remaining_slots(0) == _MAX

    def test_exactly_at_max_returns_zero(self) -> None:
        assert _POLICY.remaining_slots(_MAX) == 0

    def test_over_max_clamped_to_zero(self) -> None:
        assert _POLICY.remaining_slots(_MAX + 10) == 0

    @given(active=st.integers(min_value=0, max_value=50))
    def test_remaining_slots_never_negative(self, active: int) -> None:
        assert _POLICY.remaining_slots(active) >= 0

    @given(active=st.integers(min_value=0, max_value=_MAX - 1))
    def test_remaining_slots_positive_when_below_max(self, active: int) -> None:
        assert _POLICY.remaining_slots(active) > 0


class TestAllowedSlots:
    def test_no_participation_returns_max_concurrent(self) -> None:
        assert _POLICY.get_allowed_slots(active_experiment_count=0, recent_participation_count=0) == _MAX

    def test_cooldown_blocks_regardless_of_active_count(self) -> None:
        result = _POLICY.get_allowed_slots(
            active_experiment_count=0,
            recent_participation_count=_COOLDOWN,
        )
        assert result == 0

    def test_full_slots_blocks_regardless_of_cooldown_status(self) -> None:
        result = _POLICY.get_allowed_slots(
            active_experiment_count=_MAX,
            recent_participation_count=0,
        )
        assert result == 0

    @given(
        active=st.integers(min_value=0, max_value=20),
        recent=st.integers(min_value=0, max_value=20),
    )
    def test_allowed_slots_never_negative(self, active: int, recent: int) -> None:
        result = _POLICY.get_allowed_slots(
            active_experiment_count=active,
            recent_participation_count=recent,
        )
        assert result >= 0

    @given(
        active=st.integers(min_value=0, max_value=20),
        recent=st.integers(min_value=0, max_value=20),
    )
    def test_allowed_slots_never_exceeds_max_concurrent(self, active: int, recent: int) -> None:
        result = _POLICY.get_allowed_slots(
            active_experiment_count=active,
            recent_participation_count=recent,
        )
        assert result <= _MAX

    @given(
        active=st.integers(min_value=0, max_value=_MAX - 1),
        recent=st.integers(min_value=0, max_value=_COOLDOWN - 1),
    )
    def test_slots_positive_when_not_capped_and_not_in_cooldown(self, active: int, recent: int) -> None:
        result = _POLICY.get_allowed_slots(
            active_experiment_count=active,
            recent_participation_count=recent,
        )
        assert result > 0

    @given(
        active=st.integers(min_value=0, max_value=20),
        recent=st.integers(min_value=_COOLDOWN, max_value=50),
    )
    def test_cooldown_always_returns_zero(self, active: int, recent: int) -> None:
        assert (
            _POLICY.get_allowed_slots(
                active_experiment_count=active,
                recent_participation_count=recent,
            )
            == 0
        )
