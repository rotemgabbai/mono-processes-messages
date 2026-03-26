"""
shared.config.registry
-----------------------
Global step registry.

Each submodule registers its handlers here.
The Router looks up handlers by step name + source_module.

Resolution order:
  1. submodule-specific handler (e.g. submodule_a.transform)
  2. common handler (e.g. common.transform)
  3. KeyError – misconfigured pipeline
"""
from __future__ import annotations
from typing import Callable, Dict, Optional, Tuple

from shared.models.pipeline_message import StepResult, PipelineMessage

HandlerFn = Callable[[PipelineMessage], StepResult]

# Registry structure:
#   { source_module: { step_name: handler_fn } }
_registry: Dict[str, Dict[str, HandlerFn]] = {}


def register(step_name: str, handler: HandlerFn, module: str = "common") -> None:
    """Register a step handler.

    Args:
        step_name: Name used in the pipeline list (e.g. "transform").
        handler:   Callable that receives a PipelineMessage and returns StepResult.
        module:    The module this handler belongs to. Use "common" for the default.
    """
    _registry.setdefault(module, {})[step_name] = handler


def resolve(step_name: str, source_module: str) -> HandlerFn:
    """Return the handler for a given step, preferring the submodule's version.

    Raises:
        KeyError if no handler is found in either the submodule or common.
    """
    # Try submodule-specific first
    submodule_handler = _registry.get(source_module, {}).get(step_name)
    if submodule_handler:
        return submodule_handler

    # Fall back to common
    common_handler = _registry.get("common", {}).get(step_name)
    if common_handler:
        return common_handler

    raise KeyError(
        f"No handler registered for step '{step_name}' "
        f"(source_module='{source_module}', checked 'common' as fallback)"
    )


def list_handlers() -> Dict[str, Dict[str, str]]:
    """Return a human-readable summary of all registered handlers."""
    return {
        mod: {step: fn.__module__ + "." + fn.__qualname__ for step, fn in steps.items()}
        for mod, steps in _registry.items()
    }
