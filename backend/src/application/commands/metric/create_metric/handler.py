from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.metric.create_metric.mapper import (
    entity_to_output,
    input_to_entity,
)
from src.domain.common.value_objects.value_type import ValueType
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.metric.exceptions import InvalidMetricDataError
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.metric.create_metric.dto import (
        CreateMetricInput,
        CreateMetricOutput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.event.entities import Event
    from src.domain.user.value_objects.user_id import UserId

NUMERIC_TYPES = frozenset({ValueType.INTEGER, ValueType.DECIMAL})


class CreateMetricUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateMetricInput,
    ) -> CreateMetricOutput:
        metric = input_to_entity(dto)

        event_ids = [metric.computation_settings.event_id]
        if metric.computation_settings.denominator_event_id is not None:
            event_ids.append(metric.computation_settings.denominator_event_id)
        event_ids.extend(metric.computation_settings.require_events_ids)

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_METRICS)

            check_result = await uow.events.validate(event_ids)
            if not check_result.is_ok():
                msg = "One or more event types do not exist or are archived"
                raise EventTypeNotFoundError(msg, check_result=check_result)

            await self._validate_field_types(uow, metric, dto)

            result = await uow.metrics.save(metric)
            await uow.commit()

        return entity_to_output(result)

    @staticmethod
    async def _validate_field_types(
        uow: UnitOfWork,
        metric: object,
        dto: CreateMetricInput,
    ) -> None:
        if dto.computation_settings.event_field_key is not None:
            event = await uow.events.get_by_id(metric.computation_settings.event_id)  # type: ignore[union-attr]
            if event is not None:
                _check_field_is_numeric(event, dto.computation_settings.event_field_key, "event_field_key")

        if (
            dto.computation_settings.denominator_event_field_key is not None
            and metric.computation_settings.denominator_event_id
        ):  # type: ignore[union-attr]
            denom_event = await uow.events.get_by_id(metric.computation_settings.denominator_event_id)  # type: ignore[union-attr]
            if denom_event is not None:
                _check_field_is_numeric(
                    denom_event,
                    dto.computation_settings.denominator_event_field_key,
                    "denominator_event_field_key",
                )


def _check_field_is_numeric(
    event: Event,
    field_key: str,
    field_name: str,
) -> None:
    for param in event.required_params:
        if param.name == field_key:
            if param.value_type not in NUMERIC_TYPES:
                msg = (
                    f"{field_name} '{field_key}' references a non-numeric param "
                    f"(type: {param.value_type.value}), "
                    f"but numeric type is required"
                )
                raise InvalidMetricDataError(msg)
            return

    msg = f"{field_name} '{field_key}' does not exist in event type's required_params"
    raise InvalidMetricDataError(msg)
