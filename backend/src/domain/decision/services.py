from __future__ import annotations

import hashlib
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.experiment.value_objects.experiment.variant import Variant


# NOTE: this was tipped by llm
class VariantSelector:
    @staticmethod
    def compute_bucket(subject_id: str, experiment_id: ExperimentId) -> Decimal:
        raw = f"{subject_id}:{experiment_id.value!s}"
        digest = hashlib.sha256(raw.encode()).digest()
        return Decimal(int.from_bytes(digest[:4], "big")) / Decimal(2**32)

    @staticmethod
    def is_in_audience(subject_id: str, experiment_id: ExperimentId, audience_share: Decimal) -> bool:
        bucket = VariantSelector.compute_bucket(subject_id, experiment_id)
        return bucket < audience_share

    @staticmethod
    def select(
        variants: list[Variant],
        subject_id: str,
        experiment_id: ExperimentId,
    ) -> Variant:
        bucket = VariantSelector.compute_bucket(subject_id, experiment_id)
        cumulative = Decimal(0)
        for variant in variants:
            cumulative += variant.weight
            if bucket < cumulative:
                return variant
        return variants[-1]
