"""Repository layer for the feature store.

Provides pure persistence operations without any validation or transformation.
All higher‑level orchestration (validation, transformation) lives in the
FeatureStore class.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List

from .exceptions import StorageError

# Default JSON storage location – same as the previous implementation.
_DATA_DIR = Path(__file__).resolve().parent / "data"
_DATA_FILE = _DATA_DIR / "features.json"

# Ensure the data directory exists.
_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Process‑wide lock for thread safety.
_LOCK = threading.Lock()


def _load_all() -> List[Dict[str, Any]]:
    """Load the entire feature list from the JSON file.

    Returns an empty list if the file does not exist.
    """
    with _LOCK:
        if not _DATA_FILE.is_file():
            return []
        try:
            with _DATA_FILE.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            raise StorageError(f"Failed to read feature store: {exc}")


def _save_all(features: List[Dict[str, Any]]) -> None:
    """Write the entire feature list to the JSON file atomically."""
    with _LOCK:
        try:
            temp_path = _DATA_FILE.with_suffix(".tmp")
            with temp_path.open("w", encoding="utf-8") as f:
                json.dump(features, f, indent=2, ensure_ascii=False)
            temp_path.replace(_DATA_FILE)
        except Exception as exc:
            raise StorageError(f"Failed to write feature store: {exc}")


class FeatureRepository:
    """Simple repository exposing CRUD‑style methods.

    The API mirrors typical repository patterns but operates directly on the
    underlying JSON file. No validation or transformation is performed here.
    """

    @staticmethod
    def save(feature: Dict[str, Any]) -> None:
        """Append a single feature record.

        Args:
            feature: A dictionary representing a feature (already validated
                and transformed).
        """
        features = _load_all()
        features.append(feature)
        _save_all(features)

    @staticmethod
    def load(name: str) -> List[Dict[str, Any]]:
        """Return all feature records matching *name*."""
        return [f for f in _load_all() if f.get("name") == name]

    @staticmethod
    def update(name: str, new_feature: Dict[str, Any]) -> None:
        """Replace all records with *name* with *new_feature*."""
        all_features = _load_all()
        updated = [new_feature if f.get("name") == name else f for f in all_features]
        _save_all(updated)

    @staticmethod
    def delete(name: str) -> None:
        """Delete all feature records with *name*."""
        remaining = [f for f in _load_all() if f.get("name") != name]
        _save_all(remaining)

    @staticmethod
    def exists(name: str) -> bool:
        """Return ``True`` if any record with *name* exists."""
        return any(f.get("name") == name for f in _load_all())

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        """Return a shallow copy of all stored features."""
        return list(_load_all())

    @staticmethod
    def search(filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Return records matching all key/value pairs in *filters*."""
        results = []
        for feature in _load_all():
            if all(feature.get(k) == v for k, v in filters.items()):
                results.append(feature)
        return results

    @staticmethod
    def count() -> int:
        """Return the total number of stored feature records."""
        return len(_load_all())

    @staticmethod
    def clear() -> None:
        """Remove all feature records."""
        _save_all([])
