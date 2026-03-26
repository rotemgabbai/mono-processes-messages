"""
submodule_b.enrichment
----------------------
Overrides the common enrich step for messages with source_module='submodule-b'.

Register this handler in your bootstrap:
    from shared.config import registry
    from submodule_b.enrichment.handler import enrich
    registry.register("enrich", enrich, module="submodule-b")
"""
import logging
import time

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)


def enrich(message: PipelineMessage) -> StepResult:
    """
    Submodule-B specific enrichment.

    Adds external data lookups specific to submodule-b's domain.
    Falls back to common enrichment for the base fields.
    """
    logger.info("submodule_b.enrich | msg_id=%s", message.id)

    from common.enrichment.handler import enrich as common_enrich
    result = common_enrich(message)
    if not result.success:
        return result

    msg = result.message

    # TODO: add submodule-b-specific enrichment here
    # e.g. call an internal API, attach account info, etc.
    msg.metadata["enriched_by"] = "submodule-b"
    msg.metadata["submodule_b_processed"] = "true"

    return StepResult(message=msg)
