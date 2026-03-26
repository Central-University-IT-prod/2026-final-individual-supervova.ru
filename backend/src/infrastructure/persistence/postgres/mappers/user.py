from __future__ import annotations

from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_approver_group import (
    UserApproverGroupModel,
)
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel


def user_model_to_entity(model: UserModel) -> User:
    return User(
        id=UserId(value=model.id),
        username=model.username,
        email=model.email,
        full_name=model.full_name,
        hashed_password=HashedString(value=model.password_hash),
        roles={UserRole(r.role) for r in model.roles},
        is_active=model.is_active,
        metadata=model.user_metadata,
        approver_group_ids={UserId(value=ag.approver_id) for ag in model.approver_group},
        default_min_approves=model.default_min_approves,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def user_entity_to_model(entity: User) -> UserModel:
    user_id = entity.id.value if entity.id else uuid7()
    model = UserModel(
        id=user_id,
        username=entity.username,
        email=entity.email,
        full_name=entity.full_name,
        password_hash=entity.hashed_password.value,
        is_active=entity.is_active,
        user_metadata=entity.metadata,
        default_min_approves=entity.default_min_approves,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
    model.roles = [UserRoleModel(user_id=user_id, role=role.value) for role in entity.roles]
    model.approver_group = [
        UserApproverGroupModel(experimenter_id=user_id, approver_id=aid.value) for aid in entity.approver_group_ids
    ]
    return model
