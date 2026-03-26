from src.application.commands.decision.make_decision.dto import (
    FlagDecisionOutput,
    MakeDecisionOutput,
)
from src.domain.decision.entities import Decision
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId


def decision_to_output(
    decision: Decision,
    flag_id_to_key: dict[FeatureFlagId, str],
) -> MakeDecisionOutput:
    flags = [
        FlagDecisionOutput(
            flag_key=flag_id_to_key.get(fr.feature_flag_id, str(fr.feature_flag_id.value)),
            value=fr.value,
            is_experiment_applied=fr.is_experiment_applied,
            status=fr.status.value,
            experiment_id=fr.experiment_id.value if fr.experiment_id else None,
            variant_name=fr.variant.name if fr.variant else None,
        )
        for fr in decision.flag_results
    ]
    return MakeDecisionOutput(
        decision_id=decision.id.value,
        subject_id=decision.subject.subject_id,
        flags=flags,
    )
