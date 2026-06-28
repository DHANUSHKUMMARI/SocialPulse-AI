# analytics/models/registry.py
"""Filesystem‑based model registry.

The registry stores metadata about available models in a JSON file
``registry.json`` located in the ``MODEL_DIRECTORY`` (default ``./models``).
Each entry records the model name, version, path to the model file, and any
additional user‑provided metadata.

Typical usage::

    from analytics.models.registry import ModelRegistry
    registry = ModelRegistry()
    registry.register_model(name="social_classifier", version="1.0.0",
                           path="./models/social_classifier/1.0.0/model.joblib",
                           metadata={"accuracy": 0.93})
    model_path = registry.load_model(name="social_classifier", version="1.0.0")
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import get_settings


class ModelRegistry:
    """Simple registry that tracks model artifacts on the local filesystem.

    The registry data is persisted as a JSON file ``registry.json`` inside the
    ``MODEL_DIRECTORY``. The schema of each entry is::

        {
            "name": "model_name",
            "version": "1.0.0",
            "path": "absolute/or/relative/path/to/model.file",
            "metadata": { ... }
        }
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.MODEL_DIRECTORY)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.base_dir / "registry.json"
        if not self.registry_file.is_file():
            self._write_registry([])
        self._load_registry()

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _load_registry(self) -> None:
        with self.registry_file.open("r", encoding="utf-8") as f:
            self._entries: List[Dict[str, Any]] = json.load(f)

    def _write_registry(self, entries: List[Dict[str, Any]]) -> None:
        with self.registry_file.open("w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)

    def _persist(self) -> None:
        self._write_registry(self._entries)

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def register_model(
        self,
        name: str,
        version: str,
        path: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a new model entry or update an existing one.

        Args:
            name: Logical name of the model (e.g., ``social_classifier``).
            version: Semantic version string.
            path: Relative or absolute path to the model artefact.
            metadata: Optional dictionary with additional info (metrics, etc.).
        """
        model_path = Path(path)
        if not model_path.is_absolute():
            model_path = (self.base_dir / model_path).resolve()
        # Remove any existing entry with same name+version.
        self._entries = [
            e
            for e in self._entries
            if not (e["name"] == name and e["version"] == version)
        ]
        entry: Dict[str, Any] = {
            "name": name,
            "version": version,
            "path": str(model_path),
            "metadata": metadata or {},
        }
        self._entries.append(entry)
        self._persist()

    def list_models(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of all registered model entries."""
        return list(self._entries)

    def load_model(self, name: str, version: Optional[str] = None) -> str:
        """Retrieve the path to a model file.

        If ``version`` is omitted, the latest (by semantic version) is returned.
        Raises ``FileNotFoundError`` if the model is unknown.
        """
        candidates = [e for e in self._entries if e["name"] == name]
        if not candidates:
            raise FileNotFoundError(f"Model '{name}' not found in registry")
        if version:
            match = next((e for e in candidates if e["version"] == version), None)
            if not match:
                raise FileNotFoundError(f"Model '{name}' version '{version}' not found")
            return match["path"]
        latest = max(candidates, key=lambda e: e["version"])
        return latest["path"]

    def activate_model(self, name: str, version: str) -> None:
        """Mark a specific model version as the active one.

        This writes ``active_model.json`` used by the inference service.
        """
        active_path = self.base_dir / "active_model.json"
        active_info = {"name": name, "version": version}
        with active_path.open("w", encoding="utf-8") as f:
            json.dump(active_info, f, ensure_ascii=False, indent=2)

    def rollback_model(self, name: str, target_version: str) -> None:
        """Convenience wrapper to activate a previous version."""
        self.activate_model(name, target_version)

    def get_active_model(self) -> Dict[str, str]:
        """Return the currently active model information (name & version)."""
        active_path = self.base_dir / "active_model.json"
        if not active_path.is_file():
            raise FileNotFoundError("No active model set in the registry")
        with active_path.open("r", encoding="utf-8") as f:
            return json.load(f)


"""Filesystem‑based model registry.

The registry stores metadata about available models in a JSON file
``registry.json`` located in the ``MODEL_DIRECTORY`` (default ``./models``).
Each entry records the model name, version, path to the model file, and any
additional user‑provided metadata.

Typical usage::

    from analytics.models.registry import ModelRegistry
    registry = ModelRegistry()
    registry.register_model(name="social_classifier", version="1.0.0",
                           path="./models/social_classifier/1.0.0/model.joblib",
                           metadata={"accuracy": 0.93})
    model_path = registry.load_model(name="social_classifier", version="1.0.0")
"""

from typing import Any, Dict, List, Optional


class ModelRegistry:
    """Simple registry that tracks model artifacts on the local filesystem.

    The registry data is persisted as a JSON file ``registry.json`` inside the
    ``MODEL_DIRECTORY``. The schema of each entry is::

        {
            "name": "model_name",
            "version": "1.0.0",
            "path": "absolute/or/relative/path/to/model.file",
            "metadata": { ... }
        }
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.MODEL_DIRECTORY)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.base_dir / "registry.json"
        if not self.registry_file.is_file():
            self._write_registry([])
        self._load_registry()

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _load_registry(self) -> None:
        with self.registry_file.open("r", encoding="utf-8") as f:
            self._entries: List[Dict[str, Any]] = json.load(f)

    def _atomic_write_registry(self, entries: List[Dict[str, Any]]) -> None:
        """Write registry atomically using a temporary file.

        The temporary file is written in the same directory to ensure rename is atomic on the same filesystem.
        """
        temp_path = self.registry_file.with_name(self.registry_file.name + ".tmp")
        with temp_path.open("w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        # Replace the original file atomically
        os.replace(temp_path, self.registry_file)

    def _write_registry(self, entries: List[Dict[str, Any]]) -> None:
        # Backward compatibility: delegate to atomic write
        self._atomic_write_registry(entries)

    def _persist(self) -> None:
        self._write_registry(self._entries)

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def register_model(
        self,
        name: str,
        version: str,
        path: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a new model entry or update an existing one.

        Args:
            name: Logical name of the model (e.g., ``social_classifier``).
            version: Semantic version string.
            path: Relative or absolute path to the model artefact.
            metadata: Optional dictionary with additional info (metrics, etc.).
        """
        model_path = Path(path)
        if not model_path.is_absolute():
            model_path = (self.base_dir / model_path).resolve()
        # Remove any existing entry with same name+version.
        self._entries = [
            e
            for e in self._entries
            if not (e["name"] == name and e["version"] == version)
        ]
        entry: Dict[str, Any] = {
            "name": name,
            "version": version,
            "path": str(model_path),
            "metadata": metadata or {},
        }
        self._entries.append(entry)
        self._persist()

    def list_models(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of all registered model entries."""
        return list(self._entries)

    def load_model(self, name: str, version: Optional[str] = None) -> str:
        """Retrieve the path to a model file.

        If ``version`` is omitted, the latest (by semantic version) is returned.
        Raises ``FileNotFoundError`` if the model is unknown.
        """
        candidates = [e for e in self._entries if e["name"] == name]
        if not candidates:
            raise FileNotFoundError(f"Model '{name}' not found in registry")
        if version:
            match = next((e for e in candidates if e["version"] == version), None)
            if not match:
                raise FileNotFoundError(f"Model '{name}' version '{version}' not found")
            return match["path"]
        latest = max(candidates, key=lambda e: e["version"])
        return latest["path"]

    def activate_model(self, name: str, version: str) -> None:
        """Mark a specific model version as the active one.

        This writes ``active_model.json`` used by the inference service.
        """
        active_path = self.base_dir / "active_model.json"
        active_info = {"name": name, "version": version}
        with active_path.open("w", encoding="utf-8") as f:
            json.dump(active_info, f, ensure_ascii=False, indent=2)

    def rollback_model(self, name: str, target_version: str) -> None:
        """Convenience wrapper to activate a previous version."""
        self.activate_model(name, target_version)

    def get_active_model(self) -> Dict[str, str]:
        """Return the currently active model information (name & version)."""
        active_path = self.base_dir / "active_model.json"
        if not active_path.is_file():
            raise FileNotFoundError("No active model set in the registry")
        with active_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def current_model(self) -> Dict[str, str]:
        """Alias for get_active_model for backward compatibility.

        Returns the currently active model's name and version.
        """
        return self.get_active_model()
