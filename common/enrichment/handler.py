"""
common.enrichment
-----------------
Default enrichment step.
"""
import logging
import time

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)


def enrich(message: PipelineMessage) -> StepResult:
    """
    Default enrichment logic.

    Adds:
    - enriched_at: unix timestamp millis
    - enriched_by: "common"
    """
    logger.info("common.enrich | msg_id=%s type=%s", message.id, message.type)

    try:
        message.metadata["enriched_at"] = str(int(time.time() * 1000))
        message.metadata["enriched_by"] = "common"
        return StepResult(message=message)

    except Exception as exc:
        logger.exception("common.enrich failed for msg_id=%s", message.id)
        return StepResult(message=message, success=False, error=str(exc))
