# analytics/training/train_model.py
"""Simple training script to generate a dummy classifier model.

This script creates a small synthetic dataset, trains a LogisticRegression
model, and persists the model along with metadata and basic metrics.
It is intended for the production‑ready inference API to have a real
artifact under `models/social_classifier/1.0.0/`.
"""

import json
from pathlib import Path
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

from ..config import get_settings

# Reproducible random data generation
settings = get_settings()
rng = np.random.default_rng(42)
BASE_MODEL_DIR = (
    Path(settings.MODEL_DIRECTORY) / settings.MODEL_NAME / settings.MODEL_VERSION
)


def ensure_dirs() -> None:
    """Create model directory if it does not exist."""
    BASE_MODEL_DIR.mkdir(parents=True, exist_ok=True)


def generate_data(n_samples: int = 200):
    """Generate synthetic data matching the feature columns.

    Returns:
        X (np.ndarray): Feature matrix.
        y (np.ndarray): Labels.
        feature_columns (list[str]): List of feature names used.
    """
    DEFAULT_FEATURES = ["feat1", "feat2"]
    feature_columns = (
        settings.FEATURE_COLUMNS if settings.FEATURE_COLUMNS else DEFAULT_FEATURES
    )
    n_features = len(feature_columns)
    X = rng.standard_normal((n_samples, n_features))
    if n_features >= 2:
        y = (X[:, 0] + X[:, 1] > 0).astype(int)
    else:
        y = (X[:, 0] > 0).astype(int)
    return X, y, feature_columns


def train_and_save() -> None:
    """Train the model and persist artifacts."""
    X, y, feature_columns = generate_data()
    n_samples = X.shape[0]
    model = LogisticRegression()
    model.fit(X, y)
    model_path = BASE_MODEL_DIR / "model.joblib"
    joblib.dump(model, model_path)
    loaded = joblib.load(model_path)
    assert getattr(loaded, "n_features_in_", None) == len(feature_columns)
    metadata = {
        "model_name": settings.MODEL_NAME,
        "model_version": settings.MODEL_VERSION,
        "framework": "scikit-learn",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "features": feature_columns,
        "n_features": len(feature_columns),
        "description": "Simple logistic regression trained on synthetic data for demo purposes.",
    }
    with open(BASE_MODEL_DIR / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    preds = model.predict(X)
    metrics = {
        "accuracy": float(accuracy_score(y, preds)),
        "train_samples": n_samples,
        "train_features": len(feature_columns),
        "model_type": "LogisticRegression",
    }
    with open(BASE_MODEL_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"[train_model] Model saved to {model_path}")


if __name__ == "__main__":
    ensure_dirs()
    train_and_save()
