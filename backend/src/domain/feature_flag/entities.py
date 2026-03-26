from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from src.domain.common.base import BaseEntity
from src.domain.feature_flag.exceptions import InvalidFeatureFlagDataError
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType

if TYPE_CHECKING:
    from src.domain.common.value_objects.allowable_types import AllowableTypes
    from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
    from src.domain.user.value_objects.user_id import UserId

FLAG_KEY_REGEX = re.compile(r"^[a-z][a-z0-9_]{3,128}$")


def validate_value_matches_type(value: Any, value_type: FlagValueType) -> None:
    # bool is a subclass of int in Python, so reject bools for non-BOOLEAN types
    if isinstance(value, bool) and value_type != FlagValueType.BOOLEAN:
        msg = f"Invalid value type: {value_type}"
        raise InvalidFeatureFlagDataError(msg)
    type_matrix: dict[FlagValueType, type | tuple[type, ...]] = {
        FlagValueType.STRING: str,
        FlagValueType.BOOLEAN: bool,
        FlagValueType.INTEGER: int,
        FlagValueType.DECIMAL: (Decimal, int, float),
        FlagValueType.LIST: list,
        FlagValueType.DICT: dict,
    }
    expected = type_matrix.get(value_type)
    if expected is None:
        msg = f"Unknown value type: {value_type}"
        raise InvalidFeatureFlagDataError(msg)
    if not isinstance(value, expected):
        msg = f"Invalid value type: {value_type}"
        raise InvalidFeatureFlagDataError(msg)


@dataclass
class FeatureFlag(BaseEntity):
    id: FeatureFlagId | None
    key: str
    value_type: FlagValueType
    default_value: AllowableTypes
    owner_id: UserId | None = None
    is_archived: bool = False
    description: str | None = None
    metadata: dict[str, Any] | None = field(default=None)

    def __post_init__(self) -> None:
        self._validate_key()
        self._validate_default_value()

    def _validate_key(self) -> None:
        if not re.fullmatch(FLAG_KEY_REGEX, self.key):
            msg = (
                "Flag key must start with a lowercase letter, "
                "contain only lowercase letters, digits and underscores, "
                "and be between 3 and 128 characters long"
            )
            raise InvalidFeatureFlagDataError(msg)

    def _validate_default_value(self) -> None:
        validate_value_matches_type(self.default_value, self.value_type)

    def update_default_value(self, new_value: AllowableTypes) -> None:
        validate_value_matches_type(new_value, self.value_type)
        self.default_value = new_value
        self.updated_at = datetime.now(UTC)

    def set_description(self, description: str | None) -> None:
        self.description = description
        self._touch()

    def set_metadata(self, metadata: dict[str, Any] | None) -> None:
        self.metadata = metadata
        self._touch()
