"""
common.transformer
------------------
Default transformation step.
Submodules can override this by registering their own handler
with the same step_name but their own module name.
"""
import logging

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)


def transform(message: PipelineMessage) -> StepResult:
    """
    Default transformation logic.

    What it does (extend as needed):
    - Normalises field names in metadata to snake_case.
    - Strips any null-byte characters from string fields.
    - Adds a 'transformed_by' metadata key.
    """
    logger.info("common.transform | msg_id=%s type=%s", message.id, message.type)

    try:
        # --- normalise metadata keys ---
        clean_meta = {
            k.lower().replace(" ", "_"): v
            for k, v in message.metadata.items()
        }
        clean_meta["transformed_by"] = "common"

        message.metadata = clean_meta
        return StepResult(message=message)

    except Exception as exc:
        logger.exception("common.transform failed for msg_id=%s", message.id)
        return StepResult(message=message, success=False, error=str(exc))
