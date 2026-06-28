"""FeatureStore API for the feature store module.

This class provides a high‑level interface that orchestrates validation,
transformation, and persistence. It delegates raw persistence to the
``FeatureRepository`` which operates on a simple JSON backend.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .exceptions import (
    FeatureStoreError,
    ValidationError,
    TransformationError,
    StorageError,
)
from .validators import validate_feature
from .transformers import prepare as transform_prepare
from .repository import FeatureRepository


class FeatureStore:
    """Public API exposing CRUD and query operations for feature data.

    All methods raise ``FeatureStoreError`` (or its subclasses) on failure so
    callers have a uniform error handling experience.
    """

    # ---------------------------------------------------------------------
    # Core pipeline helpers
    # ---------------------------------------------------------------------
    @staticmethod
    def prepare(raw_feature: Dict[str, Any]) -> Dict[str, Any]:
        """Run the transformation pipeline on *raw_feature*.

        This is a thin wrapper around :func:`transformers.prepare`.
        """
        try:
            return transform_prepare(raw_feature)
        except TransformationError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def validate(feature: Dict[str, Any]) -> None:
        """Validate *feature* using the full validation pipeline."""
        try:
            validate_feature(feature)
        except ValidationError as exc:
            raise FeatureStoreError(str(exc)) from exc

    # ---------------------------------------------------------------------
    # CRUD operations
    # ---------------------------------------------------------------------
    @staticmethod
    def store(raw_feature: Dict[str, Any]) -> None:
        """Validate, transform, and persist a single feature."""
        # Validation first (on raw input).
        FeatureStore.validate(raw_feature)
        # Transformation to canonical form.
        feature = FeatureStore.prepare(raw_feature)
        # Persist.
        try:
            FeatureRepository.save(feature)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def get(name: str) -> List[Dict[str, Any]]:
        """Retrieve all features with the given *name*."""
        try:
            return FeatureRepository.load(name)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def update(name: str, raw_feature: Dict[str, Any]) -> None:
        """Validate, transform, and replace all records for *name*."""
        FeatureStore.validate(raw_feature)
        feature = FeatureStore.prepare(raw_feature)
        try:
            FeatureRepository.update(name, feature)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def delete(name: str) -> None:
        """Delete all feature records with *name*."""
        try:
            FeatureRepository.delete(name)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def exists(name: str) -> bool:
        """Return ``True`` if any feature with *name* exists."""
        try:
            return FeatureRepository.exists(name)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def list() -> List[Dict[str, Any]]:
        """Return a shallow copy of all stored features."""
        try:
            return FeatureRepository.list_all()
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def search(filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search for features matching *filters* (key/value equality)."""
        try:
            return FeatureRepository.search(filters)
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def count() -> int:
        """Return the total number of stored feature records."""
        try:
            return FeatureRepository.count()
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc

    @staticmethod
    def clear() -> None:
        """Remove all feature records from the store."""
        try:
            FeatureRepository.clear()
        except StorageError as exc:
            raise FeatureStoreError(str(exc)) from exc
