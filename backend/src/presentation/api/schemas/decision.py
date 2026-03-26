from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MakeDecisionSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    subject_id: str = Field(alias="subjectId", min_length=1)
    flag_keys: list[str] = Field(alias="flagKeys", min_length=1)
    attributes: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_flag_keys(self) -> Self:
        if len(self.flag_keys) != len(set(self.flag_keys)):
            msg = "flagKeys must not contain duplicates"
            raise ValueError(msg)
        return self


class FlagDecisionResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    flag_key: str = Field(alias="flagKey")
    value: Any
    is_experiment_applied: bool = Field(alias="isExperimentApplied")
    status: str
    experiment_id: UUID | None = Field(default=None, alias="experimentId")
    variant_name: str | None = Field(default=None, alias="variantName")


class MakeDecisionResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    decision_id: UUID = Field(alias="decisionId")
    subject_id: str = Field(alias="subjectId")
    flags: list[FlagDecisionResponseSchema]


class GetDecisionFlagResultSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    flag_key: str = Field(alias="flagKey")
    value: Any
    experiment_id: UUID | None = Field(default=None, alias="experimentId")
    variant_name: str | None = Field(default=None, alias="variantName")
    is_experiment_applied: bool = Field(alias="isExperimentApplied")


class GetDecisionResponseSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    decision_id: UUID = Field(alias="decisionId")
    subject_id: str = Field(alias="subjectId")
    subject_attributes: dict[str, Any] = Field(alias="subjectAttributes")
    flags: list[GetDecisionFlagResultSchema]
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")
