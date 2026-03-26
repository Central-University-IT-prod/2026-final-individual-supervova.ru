from datetime import UTC
from string import ascii_letters, digits, punctuation
from unicodedata import category

import pytest
from dirty_equals import IsNow
from email_validator import validate_email
from hypothesis import given
from hypothesis import strategies as st
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities import User
from src.domain.user.exceptions import CantEditApproverFieldsError, InvalidUserDataError
from src.domain.user.value_objects import UserRole
from src.domain.user.value_objects.password import Password
from src.domain.user.value_objects.user_id import UserId


def _user_id() -> UserId:
    return UserId(uuid7())


class TestUserCreation:
    def test_valid_viewer(self) -> None:
        user = User(
            id=_user_id(),
            username="valid_user",
            email="test@example.com",
            full_name="Test User",
            hashed_password=HashedString("some hash"),
            roles={UserRole.VIEWER},
            metadata=None,
        )
        assert user.username == "valid_user"
        assert user.email == "test@example.com"
        assert user.is_active is True

    def test_valid_experimenter(self) -> None:
        user = User(
            id=_user_id(),
            username="experimenter",
            email="exp@example.com",
            full_name="Experimenter",
            hashed_password=HashedString("hash"),
            roles={UserRole.EXPERIMENTER},
            metadata=None,
        )
        assert UserRole.EXPERIMENTER in user.roles


class TestExperimenterApproverGroup:
    def test_non_experimenter_with_approver_group_fields_raises(self) -> None:
        with pytest.raises(CantEditApproverFieldsError, match="experimenters"):
            User(
                id=_user_id(),
                username="viewer",
                email="v@example.com",
                full_name="V",
                hashed_password=HashedString("h"),
                roles={UserRole.VIEWER},
                metadata=None,
                approver_group_ids={_user_id()},
                default_min_approves=None,
            )

    def test_experimenter_with_approver_ids_without_default_min_approves_raises(
        self,
    ) -> None:
        with pytest.raises(InvalidUserDataError, match="default_min_approves"):
            User(
                id=_user_id(),
                username="exp",
                email="exp@example.com",
                full_name="E",
                hashed_password=HashedString("h"),
                roles={UserRole.EXPERIMENTER},
                metadata=None,
                approver_group_ids={_user_id()},
                default_min_approves=None,
            )

    def test_experimenter_with_default_min_approves_without_approver_group_raises(
        self,
    ) -> None:
        with pytest.raises(InvalidUserDataError, match="approver group"):
            User(
                id=_user_id(),
                username="exp",
                email="exp@example.com",
                full_name="E",
                hashed_password=HashedString("h"),
                roles={UserRole.EXPERIMENTER},
                metadata=None,
                approver_group_ids=set(),
                default_min_approves=2,
            )

    def test_experimenter_default_min_approves_out_of_range_raises(self) -> None:
        uid = _user_id()
        with pytest.raises(InvalidUserDataError, match="between 1 and"):
            User(
                id=_user_id(),
                username="exp",
                email="exp@example.com",
                full_name="E",
                hashed_password=HashedString("h"),
                roles={UserRole.EXPERIMENTER},
                metadata=None,
                approver_group_ids={uid},
                default_min_approves=2,
            )

    def test_experimenter_with_valid_approver_group_and_default_min_approves(
        self,
    ) -> None:
        uid = _user_id()
        user = User(
            id=_user_id(),
            username="exp",
            email="exp@example.com",
            full_name="E",
            hashed_password=HashedString("h"),
            roles={UserRole.EXPERIMENTER},
            metadata=None,
            approver_group_ids={uid},
            default_min_approves=1,
        )
        assert user.approver_group_ids == {uid}
        assert user.default_min_approves == 1


class TestUserUsername:
    @given(st.text(min_size=1, max_size=2).filter(lambda x: x.isalnum()))
    def test_too_short_raises(self, username: str) -> None:
        with pytest.raises(InvalidUserDataError):
            User(
                id=_user_id(),
                username=username,
                email="test@example.com",
                full_name="Test User",
                hashed_password=HashedString("some hash"),
                roles={UserRole.VIEWER},
                metadata=None,
            )


class TestUserEmail:
    @given(st.emails())
    def test_normalization(self, email: str) -> None:
        normalized = validate_email(email, check_deliverability=False).normalized.lower()
        user = User(
            id=_user_id(),
            username="valid_user",
            email=email.upper(),
            full_name="Test User",
            hashed_password=HashedString("hash"),
            roles={UserRole.VIEWER},
            metadata=None,
        )
        assert user.email == normalized


class TestUserRole:
    def test_set_roles(self) -> None:
        user = User(
            id=_user_id(),
            username="valid_user",
            email="test@example.com",
            full_name="Test User",
            hashed_password=HashedString("hash"),
            roles={UserRole.VIEWER},
            metadata=None,
        )
        user.set_roles({UserRole.ADMIN})
        assert user.roles == {UserRole.ADMIN}
        assert user.updated_at == IsNow(tz=UTC)


def _valid_password_strategy() -> st.SearchStrategy[str]:
    symbols_tuples = st.tuples(
        st.text(ascii_letters, min_size=1),
        st.text(digits, min_size=1),
        st.text(punctuation, min_size=1),
        st.text(min_size=5, max_size=20, alphabet=st.characters(blacklist_categories=(category("\n"),))),
    )

    return symbols_tuples.map("".join).flatmap(lambda s: st.permutations(s).map("".join))


class TestPassword:
    @given(password=_valid_password_strategy())
    def test_valid_creates_vo(self, password: str) -> None:
        p = Password(password)
        assert p.value == password

    @given(st.text(ascii_letters + digits + punctuation, max_size=7))
    def test_too_short_raises(self, password: str) -> None:
        with pytest.raises(InvalidUserDataError, match="Password"):
            Password(password)

    @given(st.text(digits + punctuation, min_size=8))
    def test_no_latin_letter_raises(self, password: str) -> None:
        with pytest.raises(InvalidUserDataError, match="Password"):
            Password(password)

    @given(st.text(ascii_letters + punctuation, min_size=8))
    def test_no_digit_raises(self, password: str) -> None:
        with pytest.raises(InvalidUserDataError, match="Password"):
            Password(password)

    @given(st.text(ascii_letters + digits, min_size=8))
    def test_no_special_char_raises(self, password: str) -> None:
        with pytest.raises(InvalidUserDataError, match="Password"):
            Password(password)
