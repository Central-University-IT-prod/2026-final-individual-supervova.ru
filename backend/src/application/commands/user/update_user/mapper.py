from src.application.commands.user.update_user.dto import UpdateUserOutput
from src.domain.user.entities import User


def entity_to_output(user: User) -> UpdateUserOutput:
    return UpdateUserOutput(
        user_id=user.id,  # type: ignore[arg-type]
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        roles=tuple(user.roles),
        created_at=user.created_at,
    )
