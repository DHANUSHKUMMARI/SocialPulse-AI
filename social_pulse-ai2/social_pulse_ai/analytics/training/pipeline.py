# analytics/training/pipeline.py
"""Training pipeline for the SocialPulse AI model.

The pipeline performs the following steps:
1. Load a CSV dataset (expects a ``label`` column for the target).
2. Split the data into training and validation sets.
3. Train a scikit‑learn classifier.
4. Evaluate the model using core metrics (accuracy, precision, recall, f1, roc_auc).
5. Persist the trained model and a ``metadata.json`` file under
   ``settings.MODEL_DIRECTORY/<model_name>/<model_version>/``.
6. Register the new model version with the filesystem‑based ``ModelRegistry``.

The pipeline is deliberately lightweight – it does not include heavy‑weight
pre‑processing or hyper‑parameter search – to fit the 2‑3 day delivery window.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Tuple

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from ..evaluation.metrics import compute_classification_metrics
from ..evaluation.report import write_evaluation_report
from .split import split_dataset

from ..config import get_settings
from ..models.registry import ModelRegistry
from .dataset import load_dataset


def _train_model(X_train: pd.DataFrame, y_train: pd.Series) -> RandomForestClassifier:
    """Train a simple RandomForest classifier.

    This function isolates the model‑training logic so it can be unit‑tested
    independently.
    """
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_train, y_train)
    return clf


# Deprecated evaluation moved to shared utilities (compute_classification_metrics).
def _evaluate_model(clf, X_val: pd.DataFrame, y_val: pd.Series) -> dict:
    """Compute core evaluation metrics.

    Returns a dictionary compatible with the ``evaluation.json`` format used by
    the API.
    """
    return {
        "accuracy": accuracy_score(y_val, y_pred),
        "precision": precision_score(y_val, y_pred, average="binary", zero_division=0),
        "recall": recall_score(y_val, y_pred, average="binary", zero_division=0),
        "f1": f1_score(y_val, y_pred, average="binary", zero_division=0),
        "roc_auc": roc_auc,
    }


class TrainingPipeline:
    """Orchestrates the end‑to‑end training workflow.

    The class is deliberately simple – it can be instantiated and ``run``
    invoked from a script or an API endpoint.
    """

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.settings = get_settings()
        self.registry = ModelRegistry()

    def run(self) -> Tuple[Path, dict]:
        """Execute the full pipeline.

        Returns:
            (model_path, metrics) – the filesystem path where the model artefact
            was saved and the dictionary of evaluation metrics.
        """
        # 1. Load data
        X, y = load_dataset(self.csv_path)

        # 2. Train/validation split
        test_size = 0.2
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        # 3. Train model
        model = _train_model(X_train, y_train)

        # 4. Evaluate
        metrics = _evaluate_model(model, X_val, y_val)

        # 5. Persist model and metadata
        model_dir = (
            Path(self.settings.MODEL_DIRECTORY)
            / self.settings.MODEL_NAME
            / self.settings.MODEL_VERSION
        )
        model_dir.mkdir(parents=True, exist_ok=True)
        model_path = model_dir / "model.joblib"
        joblib.dump(model, model_path)

        metadata = {
            "model_name": self.settings.MODEL_NAME,
            "model_version": self.settings.MODEL_VERSION,
            "trained_at": datetime.utcnow().isoformat() + "Z",
            "feature_columns": list(X.columns),
            "metrics": metrics,
        }
        meta_path = model_dir / "metadata.json"
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        # 6. Register model in the registry and activate it
        self.registry.register_model(
            name=self.settings.MODEL_NAME,
            version=self.settings.MODEL_VERSION,
            path=str(model_path),
            metadata=metadata,
        )
        self.registry.activate_model(self.settings.MODEL_NAME, self.settings.MODEL_VERSION)

        return model_path, metrics


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the training pipeline.")
    parser.add_argument(
        "csv_path",
        type=str,
        help="Path to the CSV file containing training data (must include a 'label' column).",
    )
    args = parser.parse_args()

    pipeline = TrainingPipeline(args.csv_path)
    model_path, metrics = pipeline.run()
    print(f"Model saved to: {model_path}")
    print("Evaluation metrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v:.4f}")
