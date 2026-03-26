"""
shared.config.registry
-----------------------
Global step registry.

Each submodule registers its handlers here.
The Router looks up handlers by step name + source_module.

Resolution order:
  1. Submodule-specific handler  (e.g. submodule_a.transform)
  2. Common handler              (e.g. common.transform)
  3. KeyError — misconfigured pipeline, no handler found anywhere
"""
from __future__ import annotations

import importlib
import logging
import os
from typing import Callable, Dict

from shared.models.pipeline_message import PipelineMessage, StepResult

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Step definitions
# ---------------------------------------------------------------------------

# The canonical step names used inside every pipeline list field.
# When adding a new step to the project, add its name here AND map it below.
KNOWN_STEPS = ["transform", "validate", "enrich", "notify", "persist"]

# Maps the pipeline step name -> the folder name that holds its handler.
# This exists because our folder names are descriptive nouns (e.g. "transformer")
# while the step names used at runtime are short verbs (e.g. "transform").
#
# Convention:
#   {module_name}/{folder_name}/handler.py  must expose  def {step_name}(...)
#
# Example:
#   submodule-a/transformer/handler.py  must expose  def transform(...)
#   submodule-a/validation/handler.py   must expose  def validate(...)
STEP_DIR_MAP: Dict[str, str] = {
    "transform": "transformer",
    "validate":  "validation",
    "enrich":    "enrichment",
    "notify":    "notification",
    "persist":   "persistence",
}

# ---------------------------------------------------------------------------
# Internal registry store
# ---------------------------------------------------------------------------

HandlerFn = Callable[[PipelineMessage], StepResult]

# Structure: { source_module: { step_name: handler_fn } }
# e.g. { "common": { "transform": <fn> }, "submodule-a": { "transform": <fn> } }
_registry: Dict[str, Dict[str, HandlerFn]] = {}

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def register(step_name: str, handler: HandlerFn, module: str = "common") -> None:
    """Register a handler function for a given step and module.

    Args:
        step_name: The name used in the pipeline list (e.g. "transform").
        handler:   A callable that accepts a PipelineMessage and returns a StepResult.
        module:    The owner module. Use "common" for the default fallback handler.

    Example:
        registry.register("validate", my_validate_fn, module="submodule-c")
    """
    _registry.setdefault(module, {})[step_name] = handler


def resolve(step_name: str, source_module: str) -> HandlerFn:
    """Return the best handler for a step, given the message's source module.

    Resolution order:
      1. Look for a handler registered under source_module.
      2. Fall back to the handler registered under "common".
      3. Raise KeyError if neither exists.

    Args:
        step_name:     The step to run (e.g. "validate").
        source_module: The module that owns the message (e.g. "submodule-a").

    Raises:
        KeyError: No handler found in the submodule or in common.
    """
    # 1. Prefer the submodule's own override
    handler = _registry.get(source_module, {}).get(step_name)
    if handler:
        return handler

    # 2. Fall back to common
    handler = _registry.get("common", {}).get(step_name)
    if handler:
        return handler

    raise KeyError(
        f"No handler registered for step '{step_name}' "
        f"(source_module='{source_module}', also checked 'common' as fallback)"
    )


def list_handlers() -> Dict[str, Dict[str, str]]:
    """Return a human-readable summary of every registered handler.

    Returns a nested dict: { module_name: { step_name: "module.qualname" } }
    Useful for logging on startup to confirm what got registered.
    """
    return {
        mod: {
            step: fn.__module__ + "." + fn.__qualname__
            for step, fn in steps.items()
        }
        for mod, steps in _registry.items()
    }


def auto_discover(base_dir: str) -> None:
    """Scan the project root and auto-register all submodule handlers.

    For every folder under base_dir that looks like a submodule, this function
    iterates over KNOWN_STEPS and checks whether a handler file exists at:

        {base_dir}/{module_name}/{STEP_DIR_MAP[step_name]}/handler.py

    If the file exists AND exposes a function named after the step, the handler
    is registered automatically -- no changes to main.py required.

    Skipped directories (never treated as submodules):
        - Hidden folders (starting with ".")
        - Python internals (starting with "_")
        - Infrastructure folders: common, shared, router, scripts, protos

    Args:
        base_dir: Absolute path to the monorepo root (where submodule-a/ etc. live).

    Notes:
        - Folder names may use hyphens (e.g. "submodule-a"); Python import paths
          use underscores instead ("submodule_a"). The conversion is automatic.
        - Common handlers are NOT discovered here -- they are registered explicitly
          in main.py before this function is called.
    """
    SKIP_PREFIXES = (".", "_", "common", "shared", "router", "scripts", "protos")

    discovered = 0

    for module_name in sorted(os.listdir(base_dir)):
        module_path = os.path.join(base_dir, module_name)

        # Skip files and non-submodule directories
        if not os.path.isdir(module_path):
            continue
        if module_name.startswith(SKIP_PREFIXES):
            continue

        for step_name in KNOWN_STEPS:
            # Resolve the folder name for this step (e.g. "transform" -> "transformer")
            dir_name = STEP_DIR_MAP.get(step_name, step_name)
            handler_path = os.path.join(module_path, dir_name, "handler.py")

            if not os.path.exists(handler_path):
                # No override for this step -- common will be used as fallback
                continue

            # Build the Python import path, replacing hyphens with underscores.
            # e.g. "submodule-a" + "transformer" -> "submodule_a.transformer.handler"
            import_path = f"{module_name.replace('-', '_')}.{dir_name}.handler"

            try:
                mod = importlib.import_module(import_path)
            except ImportError as exc:
                logger.warning("auto_discover: could not import %s -- %s", import_path, exc)
                continue

            # The handler file must expose a function named after the step
            if not hasattr(mod, step_name):
                logger.warning(
                    "auto_discover: %s exists but is missing function '%s' -- skipping",
                    import_path,
                    step_name,
                )
                continue

            handler_fn = getattr(mod, step_name)
            register(step_name, handler_fn, module=module_name)
            logger.info(
                "auto_discover: registered  %s.%s  ->  %s",
                module_name, step_name, import_path,
            )
            discovered += 1

    logger.info("auto_discover: done -- %d handler(s) registered from submodules", discovered)