"""
shared.models
-------------
Python-side wrappers around the generated Protobuf classes.
Import these instead of the raw proto classes everywhere in the codebase.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class PipelineMessage:
    """Python representation of pipeline.proto PipelineMessage."""
    id: str
    type: str
    payload: bytes
    pipeline: List[str]
    current_step: int = 0
    source_module: str = ""
    created_at: int = 0
    metadata: Dict[str, str] = field(default_factory=dict)

    # ------------------------------------------------------------------ #
    # Convenience helpers
    # ------------------------------------------------------------------ #

    @property
    def current_step_name(self) -> Optional[str]:
        """Return the name of the step that should run next, or None if done."""
        if self.current_step < len(self.pipeline):
            return self.pipeline[self.current_step]
        return None

    @property
    def is_complete(self) -> bool:
        return self.current_step >= len(self.pipeline)

    def advance(self) -> "PipelineMessage":
        """Return a copy of this message with current_step incremented."""
        import copy
        msg = copy.copy(self)
        msg.current_step += 1
        return msg

    # ------------------------------------------------------------------ #
    # Serialization helpers (thin wrappers – swap for real proto if needed)
    # ------------------------------------------------------------------ #

    def to_proto_bytes(self) -> bytes:
        """Serialize to protobuf bytes using the generated proto class."""
        from shared.proto_bridge import message_to_proto_bytes
        return message_to_proto_bytes(self)

    @classmethod
    def from_proto_bytes(cls, data: bytes) -> "PipelineMessage":
        """Deserialize from protobuf bytes."""
        from shared.proto_bridge import proto_bytes_to_message
        return proto_bytes_to_message(data)


@dataclass
class StepResult:
    """Returned by every step handler."""
    message: PipelineMessage        # (possibly modified) message
    success: bool = True
    error: Optional[str] = None     # human-readable error if success=False
    skip_advance: bool = False      # set True to keep current_step unchanged
