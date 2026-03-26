"""
router.main
-----------
Kafka consumer that routes PipelineMessage objects through their pipeline steps.

Flow:
  1. Consume from `in_messages`.
  2. Check message.is_complete.
     - If complete  → publish to `completed`.
     - If not       → resolve handler for current step, run it, republish to `in_messages`.
  3. Commit offset only after successful publish.
"""
import logging
import signal
import sys

from kafka import KafkaConsumer, KafkaProducer

from shared.config.kafka_config import (
    TOPIC_IN_MESSAGES,
    TOPIC_COMPLETED,
    PRODUCER_CONFIG,
    CONSUMER_CONFIG,
)
from shared.models.pipeline_message import PipelineMessage
from shared.config import registry

# Import all handlers so they self-register on startup
import common.transformer.handler      # noqa: F401
import common.validation.handler       # noqa: F401
import common.enrichment.handler       # noqa: F401
# submodule handlers are imported in their own bootstrap modules;
# mount them by adding imports here or via a plugin discovery mechanism.

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("router")

# ------------------------------------------------------------------ #
# Bootstrap: register common handlers
# ------------------------------------------------------------------ #
from common.transformer.handler import transform
from common.validation.handler  import validate
from common.enrichment.handler  import enrich

registry.register("transform", transform, module="common")
registry.register("validate",  validate,  module="common")
registry.register("enrich",    enrich,    module="common")


# ------------------------------------------------------------------ #
# Router
# ------------------------------------------------------------------ #

class Router:
    def __init__(self) -> None:
        self.consumer = KafkaConsumer(
            TOPIC_IN_MESSAGES,
            **CONSUMER_CONFIG,
        )
        self.producer = KafkaProducer(**PRODUCER_CONFIG)
        self._running = True

    # -------------------------------------------------------------- #

    def run(self) -> None:
        logger.info("Router started. Listening on '%s'", TOPIC_IN_MESSAGES)
        logger.info("Registered handlers:\n%s", registry.list_handlers())

        while self._running:
            records = self.consumer.poll(timeout_ms=500)
            for _, messages in records.items():
                for raw in messages:
                    self._handle(raw.value)
                    self.consumer.commit()

    # -------------------------------------------------------------- #

    def _handle(self, raw_bytes: bytes) -> None:
        try:
            msg = PipelineMessage.from_proto_bytes(raw_bytes)
        except Exception as exc:
            logger.error("Failed to deserialize message: %s", exc)
            return

        logger.info(
            "msg_id=%s type=%s step=%d/%d pipeline=%s",
            msg.id, msg.type, msg.current_step, len(msg.pipeline), msg.pipeline,
        )

        # ---- routing decision ----
        if msg.is_complete:
            self._publish(TOPIC_COMPLETED, msg)
            logger.info("msg_id=%s → completed", msg.id)
            return

        step_name = msg.current_step_name
        try:
            handler = registry.resolve(step_name, msg.source_module)
        except KeyError as exc:
            logger.error("msg_id=%s routing error: %s", msg.id, exc)
            return

        result = handler(msg)

        if not result.success:
            logger.warning(
                "msg_id=%s step '%s' failed: %s — skipping advance",
                msg.id, step_name, result.error,
            )
            # Dead-letter or retry logic can go here.
            return

        advanced = result.message if result.skip_advance else result.message.advance()
        self._publish(TOPIC_IN_MESSAGES, advanced)

    # -------------------------------------------------------------- #

    def _publish(self, topic: str, msg: PipelineMessage) -> None:
        self.producer.send(topic, msg.to_proto_bytes())
        self.producer.flush()

    # -------------------------------------------------------------- #

    def stop(self) -> None:
        self._running = False
        self.consumer.close()
        self.producer.close()
        logger.info("Router stopped.")


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #

def main() -> None:
    router = Router()

    def _shutdown(sig, frame):
        logger.info("Received signal %s, shutting down…", sig)
        router.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    router.run()


if __name__ == "__main__":
    main()
