import joblib
import json
from datetime import datetime
from pathlib import Path
from ..config import get_settings
from .metadata import ModelMetadata


class ModelLoader:
    """Singleton loader that caches a model instance and its metadata."""

    _model: object | None = None
    _metadata: ModelMetadata | None = None

    @classmethod
    def load(cls) -> tuple[object | None, ModelMetadata]:
        """Load the model and metadata if not already loaded.

        Returns a tuple ``(model, metadata)`` where ``model`` is the deserialized
        scikit‑learn model (or ``None`` if the file does not exist) and ``metadata``
        is a ``ModelMetadata`` instance describing the loaded artifact.
        """
        if cls._model is not None and cls._metadata is not None:
            return cls._model, cls._metadata

        settings = get_settings()
        # Construct versioned paths: models/<name>/<version>/model.pkl and metadata.json
        base_path = (
            Path(settings.MODEL_DIRECTORY)
            / settings.MODEL_NAME
            / settings.MODEL_VERSION
        )
        model_path = base_path / "model.joblib"
        meta_path = base_path / "metadata.json"

        meta = ModelMetadata(
            name=settings.MODEL_NAME,
            version=settings.MODEL_VERSION,
            feature_columns=settings.FEATURE_COLUMNS,
        )

        if model_path.is_file():
            cls._model = joblib.load(model_path)
            meta.loaded = True
            if meta_path.is_file():
                with meta_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "trained_at" in data:
                        meta.trained_at = datetime.fromisoformat(data["trained_at"])
        else:
            cls._model = None
            meta.loaded = False

        cls._metadata = meta
        return cls._model, meta

    def load_model(self) -> object | None:
        """Return the cached model, loading it if necessary."""
        model, _ = self.__class__.load()
        return model

    def get_metadata(self) -> dict:
        """Return metadata as a dict with expected keys for tests.
        The dict includes `model_name`, `model_version`, `framework`, and `training_timestamp`.
        Additional fields are retained for completeness.
        """
        _, meta = self.__class__.load()
        from dataclasses import asdict

        meta_dict = asdict(meta)
        # Map dataclass fields to test-expected keys
        result = {
            "model_name": meta_dict.get("name"),
            "model_version": meta_dict.get("version"),
            "framework": meta_dict.get("framework"),
            "training_timestamp": (
                meta_dict.get("trained_at").isoformat()
                if meta_dict.get("trained_at")
                else None
            ),
            # include other fields for potential future use
            "feature_columns": meta_dict.get("feature_columns"),
            "loaded": meta_dict.get("loaded"),
        }
        return result
