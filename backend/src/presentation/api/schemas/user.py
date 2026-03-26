from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from src.domain.user.value_objects.role import UserRole


class RoleConfigSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    roles: list[UserRole]
    approver_group_ids: list[UUID] | None = Field(default=None, alias="approverGroupIds")
    default_min_approves: int | None = Field(default=None, alias="defaultMinApproves")

    @model_validator(mode="after")
    def _validate_experimenter_fields(self) -> "RoleConfigSchema":
        has_experimenter = UserRole.EXPERIMENTER in self.roles
        has_approver_config = self.approver_group_ids is not None or self.default_min_approves is not None
        if not has_experimenter and has_approver_config:
            msg = "approverGroupIds and defaultMinApproves can only be set when EXPERIMENTER role is present"
            raise ValueError(msg)
        return self


class UserCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    email: EmailStr
    username: str
    password: str
    full_name: str = Field(alias="fullName")
    role_config: RoleConfigSchema = Field(alias="roleConfig")


class UserUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    full_name: str | None = Field(default=None, alias="fullName")
    username: str | None = None
    metadata: dict[str, str] | None = None


class UserAdminUpdateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    full_name: str | None = Field(default=None, alias="fullName")
    username: str | None = None
    metadata: dict[str, str] | None = None
    role_config: RoleConfigSchema | None = Field(default=None, alias="roleConfig")


class ApproverActionSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    target_user_id: UUID = Field(alias="targetUserId")
    approver_id: UUID = Field(alias="approverId")


class UserApproverSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    user_id: UUID = Field(alias="userId")
    username: str
    email: EmailStr
    full_name: str = Field(alias="fullName")


class UserResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    user_id: UUID = Field(alias="userId")
    username: str
    email: EmailStr
    full_name: str = Field(alias="fullName")
    roles: list[UserRole]
    is_active: bool = Field(alias="isActive")
    default_min_approves: int | None = Field(default=None, alias="defaultMinApproves")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    approver_group_ids: list[UUID] | None = Field(default=None, alias="approverGroupIds")
    approver_group: list[UserApproverSchema] | None = Field(default=None, alias="approverGroup")
