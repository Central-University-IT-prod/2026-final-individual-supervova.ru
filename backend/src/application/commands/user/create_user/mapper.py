from src.application.commands.user.create_user.dto import CreateUserInput, CreateUserOutput
from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities import User


def input_to_entity(dto: CreateUserInput, hashed_password: HashedString) -> User:
    return User(
        id=None,
        username=dto.username,
        email=dto.email,
        full_name=dto.full_name,
        hashed_password=hashed_password,
        roles=set(dto.roles),
        is_active=True,
        approver_group_ids=set(dto.approver_group_ids) if dto.approver_group_ids else set(),
        default_min_approves=dto.default_min_approves,
    )


def entity_to_output(user: User) -> CreateUserOutput:
    return CreateUserOutput(
        user_id=user.id,  # type: ignore[arg-type]
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        roles=tuple(user.roles),
        created_at=user.created_at,
    )
