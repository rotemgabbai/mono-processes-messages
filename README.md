# message-pipeline monorepo

A Kafka-based message routing pipeline that processes messages through configurable steps.

## Architecture

Every message arrives on the `in_messages` Kafka topic already serialized as Protobuf.  
The message carries a `pipeline` field — an ordered list of step names (e.g. `["transform", "validate", "enrich"]`).

The **Router** consumes `in_messages`, reads `current_step`, and dispatches the message to that step's handler.  
Each handler processes the message and republishes it back to `in_messages` with `current_step + 1`.  
When `current_step >= len(pipeline)` the Router publishes to the `completed` topic instead.

```
in_messages ──► Router ──► current_step handler ──► in_messages (loop)
                  │
                  └── (current_step ≥ len) ──► completed
```

## Monorepo structure

```
message-pipeline/
├── protos/                  # .proto definitions shared by all modules
├── shared/                  # Common models, Kafka config, base classes
│   ├── models/
│   └── config/
├── common/                  # Default step implementations
│   ├── transformer/
│   ├── validation/
│   └── enrichment/
├── router/                  # Kafka consumer + routing logic
├── submodule-a/             # Overrides common steps where needed
└── submodule-b/             # Another submodule
```
