# Dependency provider for a fresh ``ModelRegistry`` instance.
# Using a function rather than a module‑level singleton makes the router easy to
# override in tests and avoids hidden mutable state.

from ..models.registry import ModelRegistry


def get_registry() -> ModelRegistry:
    """Return a new ``ModelRegistry`` instance.

    The underlying ``ModelRegistry`` does not keep mutable in‑memory state that
    would be problematic across requests, so a fresh instance is safe and cheap.
    """
    return ModelRegistry()
