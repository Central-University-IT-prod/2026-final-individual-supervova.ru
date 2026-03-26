from __future__ import annotations

import uuid

from pydantic import BaseModel


class DeleteNotificationRuleInput(BaseModel):
    rule_id: uuid.UUID
