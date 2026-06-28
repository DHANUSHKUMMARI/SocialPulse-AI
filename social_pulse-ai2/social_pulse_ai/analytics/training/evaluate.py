# analytics/training/evaluate.py
"""Helper module to evaluate a trained model.

Uses the shared ``compute_classification_metrics`` implementation from
``analytics.evaluation.metrics`` to keep metric logic in a single place.
"""

from __future__ import annotations

from typing import Dict, Any

import pandas as pd
from sklearn.base import BaseEstimator

from ..evaluation.metrics import compute_classification_metrics


def evaluate_model(
    model: BaseEstimator, X_val: pd.DataFrame, y_val: pd.Series
) -> Dict[str, Any]:
    """Run predictions on the validation set and compute metrics.

    Args:
        model: Trained scikit‑learn estimator.
        X_val: Validation features.
        y_val: Validation targets.

    Returns:
        Dictionary of evaluation metrics.
    """
    y_pred = model.predict(X_val)
    y_proba = None
    if hasattr(model, "predict_proba"):
        y_proba = model.predict_proba(X_val)[:, 1]
    return compute_classification_metrics(y_true=y_val, y_pred=y_pred, y_proba=y_proba)
