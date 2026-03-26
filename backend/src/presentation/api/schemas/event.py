from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.application.commands.event.batch_add_event_occurrences.dto import RejectionReason


class EventTypeCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str = Field(min_length=3, max_length=128, pattern=r"^[a-z][a-z0-9_]{3,128}$")
    name: str = Field(min_length=1)
    description: str | None = None


class EventTypeResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    key: str
    name: str
    description: str | None
    is_archived: bool = Field(alias="isArchived")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class EventOccurrenceItemSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    decision_id: UUID = Field(alias="decisionId")
    event_type_key: str = Field(alias="eventTypeKey")
    event_id: UUID = Field(alias="eventId")
    event_time: datetime = Field(alias="eventTime")
    subject_id: UUID = Field(alias="subjectId")
    payload: dict[str, Any] = Field(default_factory=dict)


class EventOccurrenceBatchCreateSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    occurrences: list[EventOccurrenceItemSchema]


class RejectedOccurrenceErrorSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    index: int
    event_id: UUID = Field(alias="eventId")
    reason: RejectionReason
    message: str | None = None


class EventOccurrenceBatchResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    accepted_count: int = Field(alias="acceptedCount")
    duplicated_count: int = Field(alias="duplicatedCount")
    rejected_count: int = Field(alias="rejectedCount")
    errors: list[RejectedOccurrenceErrorSchema] = Field(default_factory=list)
