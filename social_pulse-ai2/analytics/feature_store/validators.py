"""Validators for the feature store module.

Provides a full validation pipeline for feature records. Each validator
performs a single responsibility and raises ``ValidationError`` on failure.
"""

import math
import datetime
from typing import Any, Dict, Iterable, List

from .exceptions import ValidationError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# Default numeric range for the ``value`` field. Adjust as needed.
_VALUE_RANGE = (0.0, 1_000_000.0)

# ---------------------------------------------------------------------------
# Individual validators
# ---------------------------------------------------------------------------


def validate_missing(feature: Dict[str, Any]) -> None:
    """Ensure no required field is ``None``.

    Args:
        feature: Feature dictionary to validate.

    Raises:
        ValidationError: If any required field is ``None``.
    """
    for key, value in feature.items():
        if value is None:
            raise ValidationError(f"'{key}' cannot be None")


def validate_columns(feature: Dict[str, Any]) -> None:
    """Validate that required columns are present.

    Extra columns are allowed but missing required columns raise an error.
    """
    required = {"name", "value", "timestamp"}
    missing = required.difference(feature.keys())
    if missing:
        raise ValidationError(f"Missing required fields: {', '.join(sorted(missing))}")


def validate_numeric(feature: Dict[str, Any]) -> None:
    """Validate that ``value`` is numeric (int or float)."""
    val = feature.get("value")
    if not isinstance(val, (int, float)):
        raise ValidationError("'value' must be a numeric type (int or float)")


def validate_nan(feature: Dict[str, Any]) -> None:
    """Disallow NaN values for ``value``.

    Raises ``ValidationError`` if ``value`` is a float NaN.
    """
    val = feature.get("value")
    if isinstance(val, float) and math.isnan(val):
        raise ValidationError("'value' cannot be NaN")


def validate_inf(feature: Dict[str, Any]) -> None:
    """Disallow infinite values for ``value``."""
    val = feature.get("value")
    if isinstance(val, float) and math.isinf(val):
        raise ValidationError("'value' cannot be infinite")


def validate_range(feature: Dict[str, Any]) -> None:
    """Ensure ``value`` lies within the configured numeric range.

    The range is inclusive.
    """
    val = feature.get("value")
    low, high = _VALUE_RANGE
    try:
        num = float(val)
    except Exception as exc:
        raise ValidationError(f"'value' cannot be converted to float: {exc}")
    if not (low <= num <= high):
        raise ValidationError(f"'value' {val} out of allowed range [{low}, {high}]")


def validate_empty_strings(feature: Dict[str, Any]) -> None:
    """Disallow empty strings for textual fields (currently only ``name``)."""
    name = feature.get("name")
    if isinstance(name, str) and not name.strip():
        raise ValidationError("'name' cannot be an empty string")


def _validate_timestamp_format(feature: Dict[str, Any]) -> None:
    """Validate that ``timestamp`` is an ISO‑8601 string and parsable."""
    ts = feature.get("timestamp")
    if not isinstance(ts, str):
        raise ValidationError("'timestamp' must be a string")
    try:
        datetime.datetime.fromisoformat(ts)
    except Exception as exc:
        raise ValidationError(f"Invalid timestamp format: {exc}")


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------


def validate_feature(feature: Dict[str, Any]) -> None:
    """Run the full validation pipeline on a single feature.

    The validators are executed in a deterministic order.
    """
    validate_columns(feature)
    validate_missing(feature)
    validate_numeric(feature)
    validate_nan(feature)
    validate_inf(feature)
    validate_range(feature)
    validate_empty_strings(feature)
    _validate_timestamp_format(feature)


def validate_features_batch(features: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Validate an iterable of feature dictionaries.

    Returns a list of the validated features. Any validation failure aborts the
    whole batch and raises ``ValidationError`` indicating the index.
    """
    validated: List[Dict[str, Any]] = []
    for idx, feat in enumerate(features):
        try:
            validate_feature(feat)
            validated.append(feat)
        except ValidationError as exc:
            raise ValidationError(f"Feature at index {idx} failed validation: {exc}")
    return validated
