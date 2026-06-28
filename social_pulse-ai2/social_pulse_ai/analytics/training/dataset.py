# analytics/training/dataset.py
"""Utility to load training data.

The training pipeline expects a CSV file with a column named ``label`` (the
target) and the remaining columns matching ``Settings.FEATURE_COLUMNS``.
"""

import pandas as pd
from pathlib import Path
from typing import Tuple

from ..config import get_settings


def load_dataset(csv_path: str) -> Tuple[pd.DataFrame, pd.Series]:
    """Load a CSV file and split into features (X) and target (y).

    Args:
        csv_path: Path to the CSV file containing training data.

    Returns:
        A tuple ``(X, y)`` where ``X`` is a ``DataFrame`` of feature columns and
        ``y`` is a ``Series`` of the target labels.
    """
    settings = get_settings()
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Training data not found: {csv_path}")

    df = pd.read_csv(path)
    # Expect a ``label`` column for the target.
    if "label" not in df.columns:
        raise ValueError("Training CSV must contain a 'label' column as the target")

    feature_cols = settings.FEATURE_COLUMNS
    if not feature_cols:
        # If no explicit columns are set, use all columns except the label.
        feature_cols = [c for c in df.columns if c != "label"]

    X = df[feature_cols]
    y = df["label"]
    return X, y
