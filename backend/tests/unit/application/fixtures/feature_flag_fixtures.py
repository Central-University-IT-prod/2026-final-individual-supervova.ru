from typing import Any
from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.common.value_objects.allowable_types import AllowableTypes
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_feature_flag(
    *,
    key: str = "test_flag",
    value_type: FlagValueType = FlagValueType.BOOLEAN,
    default_value: AllowableTypes = True,
    owner_id: UserId | None = None,
    description: str | None = "Test flag",
    metadata: dict[str, Any] | None = None,
    flag_id: FeatureFlagId | None = None,
) -> FeatureFlag:
    return FeatureFlag(
        id=flag_id or FeatureFlagId(uuid7()),
        key=key,
        value_type=value_type,
        default_value=default_value,
        owner_id=owner_id or UserId(uuid7()),
        description=description,
        metadata=metadata,
    )


def mock_uow_with_feature_flags(uow: MagicMock | None = None) -> MagicMock:
    if uow is None:
        uow = mock_uow()
    uow.feature_flags = MagicMock()
    uow.feature_flags.save = AsyncMock()
    uow.feature_flags.get_by_key = AsyncMock(return_value=None)
    uow.feature_flags.get_by_id = AsyncMock(return_value=None)
    return uow
