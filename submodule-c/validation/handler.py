"""
submodule_c.validation
-----------------------
Overrides the common validate step for messages with source_module='submodule-c'.

Register this handler in your bootstrap:
    from shared.config import registry
    from submodule_c.validation.handler import validate
    registry.register("validate", validate, module="submodule-c")
"""
import logging
import time

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)


def validate(message: PipelineMessage) -> StepResult:
    """
    Submodule-C specific validation.

    Extends the common validation with:
    - checks for submodule-c specific requirements
    - marks messages as validated by submodule-c
    """
    logger.info("submodule_c.validate | msg_created_at=%s", message.created_at)

    # Run common logic first (optional – call it explicitly if you want to chain)
    from common.validation.handler import validate as common_validate
    result = common_validate(message)
    if not result.success:
        return result


    # Submodule-specific additions - Validates the received msg timestamp in milliseconds.
    msg = result.message

    # Format validation - Must be a positive integer (Unix timestamp in milliseconds)
    if not isinstance(msg.created_at, int) or msg.created_at <= 0:
        error_str = "Invalid format — expected a positive integer (Unix timestamp in milliseconds)"
        logger.warning("submodule_c.validate failed msg_created_at=%s: %s", msg.created_at, error_str)
        msg.metadata["validated_by"] = "submodule-c"
        return StepResult(message=msg, error=error_str)

    now_ms = int(time.time() * 1000)

    # Time cannot be in the future
    if msg.created_at > now_ms:
        error_str = "Time is in the future — message cannot be received before it was sent"
        logger.warning("submodule_c.validate failed msg_created_at=%s: %s", msg.created_at, error_str)
        msg.metadata["validated_by"] = "submodule-c"
        return StepResult(message=msg, error=error_str)

    # Time cannot be older than one hour
    one_hour_ms = 60 * 60 * 1000
    if msg.created_at < now_ms - one_hour_ms:
        age_minutes = int((now_ms - msg.created_at) / 1000 / 60)
        error_str = f"Time is too old — message was received {age_minutes} minutes ago (maximum: 60)"
        logger.warning("submodule_c.validate failed msg_created_at=%s: %s", msg.created_at, error_str)
        msg.metadata["validated_by"] = "submodule-c"
        return StepResult(message=msg, error=error_str)

    return StepResult(message=msg)
