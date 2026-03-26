"""
common.validation
-----------------
Default validation step.
"""
import logging

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)

REQUIRED_METADATA_KEYS = []   # extend per project


def validate(message: PipelineMessage) -> StepResult:
    """
    Default validation logic.

    Checks:
    - message.id is non-empty
    - message.type is non-empty
    - message.payload is non-empty
    - all REQUIRED_METADATA_KEYS are present
    """
    logger.info("common.validate | msg_id=%s type=%s", message.id, message.type)

    errors = []

    if not message.id:
        errors.append("missing id")
    if not message.type:
        errors.append("missing type")
    if not message.payload:
        errors.append("empty payload")

    for key in REQUIRED_METADATA_KEYS:
        if key not in message.metadata:
            errors.append(f"missing required metadata key: {key}")

    if errors:
        error_str = "; ".join(errors)
        logger.warning("common.validate failed msg_id=%s: %s", message.id, error_str)
        return StepResult(message=message, success=False, error=error_str)

    message.metadata["validated_by"] = "common"
    return StepResult(message=message)
