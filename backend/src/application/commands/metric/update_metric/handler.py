from src.application.commands.metric.update_metric.dto import (
    UpdateMetricInput,
    UpdateMetricOutput,
)
from src.application.commands.metric.update_metric.mapper import entity_to_output
from src.application.interfaces.uow import UnitOfWork
from src.domain.common.value_objects.unset import UnsetType
from src.domain.metric.exceptions import MetricNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class UpdateMetricUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        key: str,
        dto: UpdateMetricInput,
    ) -> UpdateMetricOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_METRICS)
            metric = await uow.metrics.get_by_key(key)
            if metric is None:
                msg = f"Metric with key '{key}' not found"
                raise MetricNotFoundError(msg)

            if not isinstance(dto.name, UnsetType):
                metric.set_name(dto.name)
            if not isinstance(dto.description, UnsetType):
                metric.set_description(dto.description)

            await uow.metrics.save(metric)
            await uow.commit()

        return entity_to_output(metric)
