"""
shared.config.kafka_config
---------------------------
Central place for all Kafka topic names and consumer/producer settings.
Override via environment variables in production.
"""
import os

KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Topics
TOPIC_IN_MESSAGES: str = os.getenv("TOPIC_IN_MESSAGES", "in_messages")
TOPIC_COMPLETED: str   = os.getenv("TOPIC_COMPLETED",   "completed")

# Consumer group
ROUTER_CONSUMER_GROUP: str = os.getenv("ROUTER_CONSUMER_GROUP", "router-group")

# Producer defaults
PRODUCER_CONFIG: dict = {
    "bootstrap_servers": KAFKA_BOOTSTRAP_SERVERS,
    "acks": "all",
    "retries": 3,
}

# Consumer defaults
CONSUMER_CONFIG: dict = {
    "bootstrap_servers": KAFKA_BOOTSTRAP_SERVERS,
    "group_id": ROUTER_CONSUMER_GROUP,
    "auto_offset_reset": "earliest",
    "enable_auto_commit": False,
}
