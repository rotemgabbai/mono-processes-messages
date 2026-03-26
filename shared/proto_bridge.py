"""
shared.proto_bridge
--------------------
Thin serialization layer between PipelineMessage (Python dataclass)
and the Protobuf wire format.

Right now this uses a JSON-over-bytes fallback so the project runs
without compiling the .proto file first.

To switch to real Protobuf:
  1. Compile:  python -m grpc_tools.protoc -I ./protos --python_out=./shared/proto_gen ./protos/pipeline.proto
  2. Replace the functions below to use the generated pipeline_pb2 module.
"""
from __future__ import annotations
import json

from shared.models.pipeline_message import PipelineMessage


def message_to_proto_bytes(msg: PipelineMessage) -> bytes:
    """Serialize PipelineMessage → bytes (JSON fallback)."""
    data = {
        "id":            msg.id,
        "type":          msg.type,
        "payload":       list(msg.payload),       # bytes → list[int]
        "pipeline":      msg.pipeline,
        "current_step":  msg.current_step,
        "source_module": msg.source_module,
        "created_at":    msg.created_at,
        "metadata":      msg.metadata,
    }
    return json.dumps(data).encode("utf-8")


def proto_bytes_to_message(data: bytes) -> PipelineMessage:
    """Deserialize bytes → PipelineMessage (JSON fallback)."""
    d = json.loads(data.decode("utf-8"))
    return PipelineMessage(
        id=d["id"],
        type=d["type"],
        payload=bytes(d["payload"]),
        pipeline=d["pipeline"],
        current_step=d.get("current_step", 0),
        source_module=d.get("source_module", ""),
        created_at=d.get("created_at", 0),
        metadata=d.get("metadata", {}),
    )
