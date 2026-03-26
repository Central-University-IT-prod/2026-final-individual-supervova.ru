from src.application.commands.guardrail.update_guardrail.dto import UpdateGuardrailOutput
from src.domain.guardrail.entities.guardrail import Guardrail


def entity_to_output(entity: Guardrail) -> UpdateGuardrailOutput:
    return UpdateGuardrailOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        metric_id=entity.metric_id.value,
        threshold=entity.threshold,
        observation_window_seconds=int(entity.observation_window.window.total_seconds()),
        action=entity.action,
        scope=entity.scope,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
