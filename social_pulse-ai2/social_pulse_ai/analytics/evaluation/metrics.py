# analytics/evaluation/metrics.py
"""Evaluation utilities for model performance.

Provides a simple function to compute common classification metrics compatible
with the JSON schema used by the API.
"""

from __future__ import annotations

from typing import Dict, Any

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)


def compute_classification_metrics(y_true, y_pred, y_proba=None) -> Dict[str, Any]:
    """Compute core classification metrics.

    Args:
        y_true: Ground‑truth labels.
        y_pred: Predicted labels.
        y_proba: Optional probability estimates for the positive class.

    Returns:
        A dictionary with ``accuracy``, ``precision``, ``recall``, ``f1`` and
        ``roc_auc``. ``roc_auc`` is ``nan`` when ``y_proba`` is not provided.
    """
    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, average="binary", zero_division=0),
        "recall": recall_score(y_true, y_pred, average="binary", zero_division=0),
        "f1": f1_score(y_true, y_pred, average="binary", zero_division=0),
    }
    if y_proba is not None:
        try:
            metrics["roc_auc"] = roc_auc_score(y_true, y_proba)
        except Exception:
            metrics["roc_auc"] = float("nan")
    else:
        metrics["roc_auc"] = float("nan")
    return metrics
