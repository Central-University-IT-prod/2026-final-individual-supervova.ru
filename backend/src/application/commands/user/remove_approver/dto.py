from dataclasses import dataclass

from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class RemoveApproverInput:
    target_user_id: UserId
    approver_id: UserId
