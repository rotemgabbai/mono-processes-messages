"""
scripts/produce_test_message.py
--------------------------------
Produces a sample PipelineMessage to `in_messages` for local testing.

Usage:
    python scripts/produce_test_message.py
"""
import uuid
import time
import json
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kafka import KafkaProducer
from shared.config.kafka_config import TOPIC_IN_MESSAGES, PRODUCER_CONFIG
from shared.models.pipeline_message import PipelineMessage
from shared.proto_bridge import message_to_proto_bytes


def main():
    msg = PipelineMessage(
        id=str(uuid.uuid4()),
        type="order",
        payload=json.dumps({"item": "widget", "qty": 3}).encode(),
        pipeline=["transform", "validate", "enrich"],
        current_step=0,
        source_module="submodule-a",
        created_at=int(time.time() * 1000),
        metadata={"source": "web", "region": "il"},
    )

    producer = KafkaProducer(**PRODUCER_CONFIG)
    producer.send(TOPIC_IN_MESSAGES, message_to_proto_bytes(msg))
    producer.flush()
    producer.close()
    print(f"✓ Produced message id={msg.id} pipeline={msg.pipeline}")


if __name__ == "__main__":
    main()
