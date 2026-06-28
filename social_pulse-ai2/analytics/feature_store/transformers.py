"""Transformers for the feature store module.

Implements a multi‑step preparation pipeline that can be reused by the
FeatureStore API and downstream components.
"""

from __future__ import annotations

import datetime
from typing import Any, Dict, List

from .exceptions import TransformationError

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def _ensure_iso_timestamp(ts: Any) -> str:
    """Convert ``ts`` to an ISO‑8601 string.

    Accepts ``datetime`` objects or strings; raises ``TransformationError``
    for unsupported values.
    """
    if isinstance(ts, datetime.datetime):
        return ts.isoformat()
    if isinstance(ts, str):
        try:
            datetime.datetime.fromisoformat(ts)
            return ts
        except Exception as exc:
            raise TransformationError(f"Invalid timestamp string: {exc}")
    raise TransformationError("Timestamp must be a string or datetime instance")


# ---------------------------------------------------------------------------
# Pipeline steps
# ---------------------------------------------------------------------------


def fill_missing(feature: Dict[str, Any]) -> Dict[str, Any]:
    """Populate missing required fields with sensible defaults.

    - ``name`` → ``"unknown"``
    - ``value`` → ``0``
    - ``timestamp`` → ``datetime.utcnow()``
    """
    filled = feature.copy()
    filled.setdefault("name", "unknown")
    filled.setdefault("value", 0)
    filled.setdefault("timestamp", datetime.datetime.utcnow())
    return filled


def encode(feature: Dict[str, Any]) -> Dict[str, Any]:
    """Encode categorical fields.

    Currently normalises the ``name`` field to lower‑case and stripped.
    Future extensions could map strings to integer IDs or one‑hot vectors.
    """
    encoded = feature.copy()
    name = encoded.get("name")
    if isinstance(name, str):
        encoded["name"] = name.strip().lower()
    return encoded


def normalize(feature: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise numeric ``value``.

    Applies min‑max scaling to the range ``0``‑``1_000_000`` and clips out‑of‑
    range values. The scaled value is stored back as a float between 0 and 1.
    """
    normalized = feature.copy()
    try:
        val = float(normalized.get("value", 0))
    except Exception as exc:
        raise TransformationError(f"Cannot convert 'value' to float: {exc}")
    low, high = 0.0, 1_000_000.0
    clipped = max(low, min(high, val))
    normalized["value"] = (clipped - low) / (high - low)
    return normalized


def convert_timestamp(feature: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure ``timestamp`` is an ISO‑8601 string.

    Delegates to ``_ensure_iso_timestamp`` for validation.
    """
    converted = feature.copy()
    converted["timestamp"] = _ensure_iso_timestamp(converted.get("timestamp"))
    return converted


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def prepare(raw_feature: Dict[str, Any]) -> Dict[str, Any]:
    """Run the full transformation pipeline.

    Order follows the design document:
    ``fill_missing → encode → normalize → convert_timestamp``.
    """
    step1 = fill_missing(raw_feature)
    step2 = encode(step1)
    step3 = normalize(step2)
    step4 = convert_timestamp(step3)
    return step4


def transform_feature(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Legacy wrapper kept for backward compatibility.

    Simply forwards to :func:`prepare`.
    """
    return prepare(raw)


def transform_features_batch(raw_batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Apply the preparation pipeline to a collection of raw features."""
    return [prepare(item) for item in raw_batch]
