"""
submodule_a.transformer
-----------------------
Overrides the common transform step for messages with source_module='submodule-a'.

Register this handler in your bootstrap:
    from shared.config import registry
    from submodule_a.transformer.handler import transform
    registry.register("transform", transform, module="submodule-a")
"""
import logging

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)


def transform(message: PipelineMessage) -> StepResult:
    """
    Submodule-A specific transformation.

    Extends the common transform with:
    - uppercases the 'source' metadata field if present
    - marks messages as processed by submodule-a
    """
    logger.info("submodule_a.transform | msg_id=%s", message.id)

    # Run common logic first (optional – call it explicitly if you want to chain)
    from common.transformer.handler import transform as common_transform
    result = common_transform(message)
    if not result.success:
        return result

    # Submodule-specific additions
    msg = result.message
    if "source" in msg.metadata:
        msg.metadata["source"] = msg.metadata["source"].upper()
    msg.metadata["transformed_by"] = "submodule-a"

    return StepResult(message=msg)
