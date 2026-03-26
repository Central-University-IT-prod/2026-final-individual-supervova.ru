from datetime import UTC
from decimal import Decimal

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.exceptions import InvalidFeatureFlagDataError
from src.domain.feature_flag.value_objects import FeatureFlagId, FlagValueType
from src.domain.user.value_objects.user_id import UserId


def _flag_id() -> FeatureFlagId:
    return FeatureFlagId(uuid7())


def _owner_id() -> UserId:
    return UserId(uuid7())


class TestFeatureFlagCreation:
    def test_valid_string_flag(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="default",
            owner_id=_owner_id(),
        )
        assert flag.key == "valid_key"
        assert flag.default_value == "default"
        assert flag.value_type == FlagValueType.STRING

    def test_valid_boolean_flag(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_bool",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            owner_id=_owner_id(),
        )
        assert flag.default_value is False

    def test_valid_integer_flag(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_int",
            value_type=FlagValueType.INTEGER,
            default_value=42,
            owner_id=_owner_id(),
        )
        assert flag.default_value == 42

    def test_valid_decimal_flag(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_dec",
            value_type=FlagValueType.DECIMAL,
            default_value=Decimal("3.14"),
            owner_id=_owner_id(),
        )
        assert flag.default_value == Decimal("3.14")

    def test_valid_flag_with_metadata(self) -> None:
        meta = {"team": "backend", "priority": "high"}
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_meta",
            value_type=FlagValueType.STRING,
            default_value="v",
            owner_id=_owner_id(),
            metadata=meta,
        )
        assert flag.metadata == meta

    def test_key_too_short_raises(self) -> None:
        with pytest.raises(InvalidFeatureFlagDataError, match="lowercase letter"):
            FeatureFlag(
                id=_flag_id(),
                key="ab",
                value_type=FlagValueType.STRING,
                default_value="x",
                owner_id=_owner_id(),
            )

    def test_key_starts_with_digit_raises(self) -> None:
        with pytest.raises(InvalidFeatureFlagDataError, match="lowercase letter"):
            FeatureFlag(
                id=_flag_id(),
                key="4invalid",
                value_type=FlagValueType.STRING,
                default_value="x",
                owner_id=_owner_id(),
            )

    def test_key_contains_invalid_char_raises(self) -> None:
        with pytest.raises(InvalidFeatureFlagDataError, match="lowercase"):
            FeatureFlag(
                id=_flag_id(),
                key="invalid-key",
                value_type=FlagValueType.STRING,
                default_value="x",
                owner_id=_owner_id(),
            )

    def test_integer_flag_with_non_numeric_default_raises(self) -> None:
        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            FeatureFlag(
                id=_flag_id(),
                key="valid_key",
                value_type=FlagValueType.INTEGER,
                default_value="not_a_number",
                owner_id=_owner_id(),
            )

    def test_decimal_flag_with_invalid_default_raises(self) -> None:
        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            FeatureFlag(
                id=_flag_id(),
                key="valid_key",
                value_type=FlagValueType.DECIMAL,
                default_value="not_decimal",
                owner_id=_owner_id(),
            )


class TestFeatureFlagUpdateDefaultValue:
    def test_update_string_value(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="old",
            owner_id=_owner_id(),
        )
        flag.update_default_value("new")
        assert flag.default_value == "new"
        assert flag.updated_at == IsNow(tz=UTC)

    def test_update_boolean_value_with_bool(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_bool",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=_owner_id(),
        )
        flag.update_default_value(False)
        assert flag.default_value is False
        assert flag.updated_at == IsNow(tz=UTC)

    def test_update_boolean_value_with_string_raises(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="feat_bool",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=_owner_id(),
        )
        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            flag.update_default_value("True")

    def test_update_invalid_type_raises(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.INTEGER,
            default_value=1,
            owner_id=_owner_id(),
        )
        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            flag.update_default_value("not_an_integer")

    def test_touch_called_on_update(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="v",
            owner_id=_owner_id(),
        )
        flag.update_default_value("v2")
        assert flag.default_value == "v2"
        assert flag.updated_at == IsNow(tz=UTC)


class TestFeatureFlagSetMetadata:
    def test_set_metadata(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="x",
            owner_id=_owner_id(),
        )
        flag.set_metadata({"env": "staging"})
        assert flag.metadata == {"env": "staging"}
        assert flag.updated_at == IsNow(tz=UTC)

    def test_set_metadata_to_none(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="x",
            owner_id=_owner_id(),
            metadata={"old": "data"},
        )
        flag.set_metadata(None)
        assert flag.metadata is None


class TestFeatureFlagSetDescription:
    def test_set_description(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="x",
            owner_id=_owner_id(),
        )
        flag.set_description("new desc")
        assert flag.description == "new desc"
        assert flag.updated_at == IsNow(tz=UTC)

    def test_set_description_to_none(self) -> None:
        flag = FeatureFlag(
            id=_flag_id(),
            key="valid_key",
            value_type=FlagValueType.STRING,
            default_value="x",
            owner_id=_owner_id(),
            description="old",
        )
        flag.set_description(None)
        assert flag.description is None
