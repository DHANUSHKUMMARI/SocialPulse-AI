"""Feature Store package initialization.

Provides high‑level API for storing, retrieving, validating, and transforming feature data.
"""

from .store import FeatureStore
from .repository import FeatureRepository
from .exceptions import FeatureStoreError, ValidationError
from .validators import validate_feature_dict
from .transformers import transform_features, prepare_features

__all__ = [
    "FeatureStore",
    "FeatureRepository",
    "FeatureStoreError",
    "ValidationError",
    "validate_feature_dict",
    "transform_features",
    "prepare_features",
]
