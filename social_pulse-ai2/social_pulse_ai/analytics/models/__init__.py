# analytics/models/__init__.py
"""Analytics model registry and loader package."""

from .registry import ModelRegistry
from .loader import ModelLoader

__all__ = ["ModelRegistry", "ModelLoader"]
