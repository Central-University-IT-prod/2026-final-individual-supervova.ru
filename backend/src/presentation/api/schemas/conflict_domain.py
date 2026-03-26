from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


class ConflictDomainCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(min_length=1, max_length=128)
    policy: ConflictPolicy
    description: str | None = None


class ConflictDomainResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    name: str
    policy: ConflictPolicy
    description: str | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ConflictDomainListItemSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    name: str
    policy: ConflictPolicy
    description: str | None = None


class ConflictDomainListResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[ConflictDomainListItemSchema]
    total: int
