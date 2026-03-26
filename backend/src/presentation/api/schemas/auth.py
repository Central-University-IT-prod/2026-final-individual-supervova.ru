from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from src.domain.user.value_objects.role import UserRole


class LoginRequestSchema(BaseModel):
    username: str
    password: str


class TokenPairSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    access_token: str = Field(alias="accessToken")
    refresh_token: str = Field(alias="refreshToken")


class LoginResponseSchema(TokenPairSchema):
    user_id: UUID = Field(alias="userId")
    username: str
    email: EmailStr
    full_name: str = Field(alias="fullName")
    roles: list[UserRole]
    approver_group_ids: list[UUID] = Field(alias="approverGroupIds")
    default_min_approves: int | None = Field(alias="defaultMinApproves")
    created_at: datetime = Field(alias="createdAt")


class RefreshRequestSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    refresh_token: str = Field(alias="refreshToken")
