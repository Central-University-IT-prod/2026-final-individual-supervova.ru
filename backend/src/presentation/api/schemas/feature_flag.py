from datetime import datetime
from decimal import Decimal
from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType

_VALUE_TYPE_CHECK: dict[FlagValueType, type | tuple[type, ...]] = {
    FlagValueType.STRING: str,
    FlagValueType.BOOLEAN: bool,
    FlagValueType.INTEGER: int,
    FlagValueType.DECIMAL: (Decimal, int, float),
    FlagValueType.LIST: list,
    FlagValueType.DICT: dict,
}


class FeatureFlagCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str = Field(min_length=3, max_length=128, pattern=r"^[a-z][a-z0-9_]{3,128}$")
    value_type: FlagValueType = Field(alias="valueType")
    default_value: Any = Field(alias="defaultValue")
    owner_id: UUID | None = Field(default=None, alias="ownerId")
    description: str | None = None
    metadata: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_default_value_type(self) -> Self:
        value = self.default_value
        vt = self.value_type
        if isinstance(value, bool) and vt != FlagValueType.BOOLEAN:
            msg = f"defaultValue must be of type {vt.value}, got boolean"
            raise ValueError(msg)
        expected = _VALUE_TYPE_CHECK.get(vt)
        if expected is not None and not isinstance(value, expected):
            msg = f"defaultValue must be of type {vt.value}"
            raise ValueError(msg)
        return self


class FeatureFlagUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    default_value: Any | None = Field(default=None, alias="defaultValue")
    description: str | None = None
    metadata: dict[str, Any] | None = None


class FeatureFlagResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    value_type: FlagValueType = Field(alias="valueType")
    default_value: Any = Field(alias="defaultValue")
    owner_id: UUID | None = Field(alias="ownerId")
    description: str | None
    metadata: dict[str, Any] | None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class FeatureFlagOwnerSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    user_id: UUID = Field(alias="userId")
    username: str
    email: str
    full_name: str = Field(alias="fullName")


class FeatureFlagDetailResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    value_type: FlagValueType = Field(alias="valueType")
    default_value: Any = Field(alias="defaultValue")
    owner_id: UUID | None = Field(alias="ownerId")
    description: str | None
    metadata: dict[str, Any] | None
    is_archived: bool = Field(alias="isArchived")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    owner: FeatureFlagOwnerSchema | None = None
