from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.experiment.update_experiment.mapper import (
    build_detail_output,
    input_variants_to_domain,
)
from src.domain.common.value_objects.unset import UNSET
from src.domain.experiment.exceptions import ExperimentNotFoundError, VariantValueTypeMismatchError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.feature_flag.entities import validate_value_matches_type
from src.domain.feature_flag.exceptions import InvalidFeatureFlagDataError
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.dto import ExperimentDetailOutput
    from src.application.commands.experiment.update_experiment.dto import (
        UpdateExperimentInput,
        UpdateVariantInput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.experiment.entities.revision import ExperimentRevision
    from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
    from src.domain.user.value_objects.user_id import UserId


class UpdateExperimentUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: UpdateExperimentInput,
    ) -> ExperimentDetailOutput:
        experiment_id = ExperimentId(value=dto.experiment_id)

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EXPERIMENTS)

            experiment = await uow.experiments.get_by_id(experiment_id)
            if experiment is None:
                msg = f"Experiment with id {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            revision = await uow.experiment_revisions.get_current_revision_by_experiment_id(experiment_id)
            if revision is None:
                msg = f"Experiment with id {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            if dto.variants is not UNSET:
                flag = await uow.feature_flags.get_by_id(experiment.feature_flag_id)
                self._validate_variant_types(dto.variants, flag.value_type)  # type: ignore[arg-type]
                revision.set_variants(input_variants_to_domain(dto.variants))  # type: ignore[arg-type]

            await self._apply_metric_updates(uow, dto, revision)
            await self._apply_guardrail_updates(uow, dto, revision)
            self._apply_scalar_updates(dto, revision)

            await uow.experiment_revisions.save(revision)
            await uow.commit()

            reviews = await uow.experiment_reviews.get_by_revision_id(revision.id)  # type: ignore[arg-type]

        return build_detail_output(experiment, revision, reviews)

    @staticmethod
    async def _apply_metric_updates(
        uow: UnitOfWork,
        dto: UpdateExperimentInput,
        revision: ExperimentRevision,
    ) -> None:
        if dto.metric_ids is not UNSET:
            metric_ids = [MetricId(value=mid) for mid in dto.metric_ids]  # type: ignore[union-attr]
            await uow.metrics.ensure_exists(metric_ids)
            revision.set_metric_ids(metric_ids)

        if dto.primary_metric_id is not UNSET:
            primary = MetricId(value=dto.primary_metric_id) if dto.primary_metric_id is not None else None  # type: ignore[arg-type]
            if primary is not None:
                await uow.metrics.ensure_exists([primary])
            revision.set_primary_metric(primary)

    @staticmethod
    async def _apply_guardrail_updates(
        uow: UnitOfWork,
        dto: UpdateExperimentInput,
        revision: ExperimentRevision,
    ) -> None:
        if dto.guardrail_ids is not UNSET:
            guardrail_ids = [GuardrailId(value=gid) for gid in dto.guardrail_ids]  # type: ignore[union-attr]
            await uow.guardrails.ensure_active(guardrail_ids)
            revision.set_guardrail_ids(guardrail_ids)

    @staticmethod
    def _apply_scalar_updates(dto: UpdateExperimentInput, revision: ExperimentRevision) -> None:
        if dto.name is not UNSET:
            revision.rename(dto.name)  # type: ignore[arg-type]
        if dto.audience_share is not UNSET:
            revision.change_audience_share(dto.audience_share)  # type: ignore[arg-type]
        if dto.description is not UNSET:
            revision.set_description(dto.description)  # type: ignore[arg-type]

    @staticmethod
    def _validate_variant_types(variants: list[UpdateVariantInput], flag_value_type: FlagValueType) -> None:
        for variant in variants:
            try:
                validate_value_matches_type(variant.value, flag_value_type)
            except InvalidFeatureFlagDataError:
                msg = (
                    f"Variant '{variant.name}' value '{variant.value}' "
                    f"is incompatible with flag value type '{flag_value_type}'"
                )
                raise VariantValueTypeMismatchError(msg) from None
