# analytics/training/split.py
"""Utility functions for splitting datasets.

Provides a thin wrapper around ``sklearn.model_selection.train_test_split`` to
standardise the split ratio and random state across the project.
"""

from __future__ import annotations

from typing import Tuple
import pandas as pd
from sklearn.model_selection import train_test_split


def split_dataset(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split features and target into training and validation sets.

    Returns ``X_train, X_val, y_train, y_val``.
    """
    return train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )
