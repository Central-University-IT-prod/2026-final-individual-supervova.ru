from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.experiment.create_experiment.mapper import (
    build_detail_output,
    input_to_experiment,
    input_to_revision,
)
from src.domain.common.exceptions import IsArchivedError
from src.domain.experiment.exceptions import (
    ExperimentAlreadyExistsForFlagError,
    VariantValueTypeMismatchError,
)
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.feature_flag.entities import validate_value_matches_type
from src.domain.feature_flag.exceptions import (
    FeatureFlagNotFoundError,
    InvalidFeatureFlagDataError,
)
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.create_experiment.dto import (
        CreateExperimentInput,
        VariantInput,
    )
    from src.application.commands.experiment.dto import ExperimentDetailOutput
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
    from src.domain.user.value_objects.user_id import UserId


class CreateExperimentUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateExperimentInput,
    ) -> ExperimentDetailOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.CREATE_EXPERIMENTS)

            flag = await uow.feature_flags.get_by_key(dto.flag_key)
            if flag is None:
                msg = f"Feature flag with key '{dto.flag_key}' not found"
                raise FeatureFlagNotFoundError(msg)

            if flag.is_archived:
                msg = f"Feature flag '{dto.flag_key}' is archived"
                raise IsArchivedError(msg, archived_values=[dto.flag_key])

            status = await uow.experiment_revisions.get_active_status_by_feature_flag_id(flag.id)
            if status in (ExperimentStatus.RUNNING, ExperimentStatus.PAUSED):
                msg = f"An active experiment already exists for flag '{dto.flag_key}'"
                raise ExperimentAlreadyExistsForFlagError(msg)

            self._validate_variant_types(dto.variants, flag.value_type)

            metric_ids = [MetricId(value=metric_id) for metric_id in dto.metric_ids]
            guardrail_ids = [GuardrailId(value=guardrail_id) for guardrail_id in dto.guardrail_ids]
            primary_metric_id = MetricId(value=dto.primary_metric_id) if dto.primary_metric_id else None

            if guardrail_ids:
                await uow.guardrails.ensure_active(guardrail_ids)

            all_metric_ids = list(metric_ids)
            if primary_metric_id and primary_metric_id not in all_metric_ids:
                all_metric_ids.append(primary_metric_id)

            experiment = input_to_experiment(initiator_id, flag.id)  # type: ignore[arg-type]
            await uow.experiments.save(experiment)

            revision = input_to_revision(
                dto,
                experiment.id,  # type: ignore[arg-type]
                metric_ids=metric_ids,
                guardrail_ids=guardrail_ids,
                primary_metric_id=primary_metric_id,
            )

            await uow.experiment_revisions.save(revision)
            await uow.commit()

        return build_detail_output(experiment, revision)

    @staticmethod
    def _validate_variant_types(variants: list[VariantInput], flag_value_type: FlagValueType) -> None:
        for variant in variants:
            try:
                validate_value_matches_type(variant.value, flag_value_type)
            except InvalidFeatureFlagDataError:
                msg = (
                    f"Variant '{variant.name}' value '{variant.value}' "
                    f"is incompatible with flag value type '{flag_value_type}'"
                )
                raise VariantValueTypeMismatchError(msg) from None
