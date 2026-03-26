from src.application.commands.experiment.review_experiment.dto import ReviewExperimentInput
from src.domain.experiment.entities.review import ExperimentReview
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.experiment.value_objects.review.review_id import ReviewId
from src.domain.user.value_objects.user_id import UserId


def input_to_review(
    dto: ReviewExperimentInput,
    revision_id: RevisionId,
    approver_id: UserId,
    review_id: ReviewId,
) -> ExperimentReview:
    return ExperimentReview(
        id=review_id,
        experiment_revision_id=revision_id,
        action=dto.action,
        approver_id=approver_id,
        comment=dto.comment,
    )
