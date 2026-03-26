from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.infrastructure.persistence.postgres.mappers.experiment import (
    experiment_entity_to_model,
    experiment_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.conflict_domain import (
    ConflictDomainModel,
)
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.experiment.entities.experiment import Experiment
    from src.domain.experiment.value_objects import ExperimentId


class SqlAlchemyExperimentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, experiment: Experiment) -> None:
        model = experiment_entity_to_model(experiment)

        if experiment.conflict_domain_ids:
            raw_ids = [cd.value for cd in experiment.conflict_domain_ids]
            domains = await self._session.scalars(
                select(ConflictDomainModel).where(
                    ConflictDomainModel.id.in_(raw_ids),
                ),
            )
            model.conflict_domains = list(domains.all())
        else:
            model.conflict_domains = []

        await self._session.merge(model)

    async def get_by_id(self, experiment_id: ExperimentId) -> Experiment | None:
        result = await self._session.scalar(
            select(ExperimentModel)
            .where(ExperimentModel.id == experiment_id.value)
            .options(
                selectinload(ExperimentModel.completion_decision),
                selectinload(ExperimentModel.conflict_domains),
            ),
        )
        return experiment_model_to_entity(result) if result else None
