from typing import List, Dict, Tuple, Any


class ValidationError(Exception):
    """Exception raised when feature validation fails."""

    pass


def validate_missing(data: Dict[str, Any], required: List[str]) -> None:
    """Raise ValidationError if any required key is missing from ``data``.

    Args:
        data: Input feature dictionary.
        required: List of required keys.
    """
    missing = [key for key in required if key not in data]
    if missing:
        raise ValidationError(f"Missing columns: {', '.join(missing)}")


def validate_types(data: Dict[str, Any], schema: Dict[str, type]) -> None:
    """Validate that each key in ``schema`` has a value of the expected type.

    Args:
        data: Input feature dictionary.
        schema: Mapping of key to expected Python type (e.g., int, float, str).
    """
    mismatches = []
    for key, expected_type in schema.items():
        if key not in data:
            continue  # Missing handled by ``validate_missing``
        if not isinstance(data[key], expected_type):
            mismatches.append(
                f"{key} (expected {expected_type.__name__}, got {type(data[key]).__name__})"
            )
    if mismatches:
        raise ValidationError("Type mismatches: " + ", ".join(mismatches))


def validate_nan(data: Dict[str, Any]) -> None:
    """Raise ValidationError if any numeric value is NaN."""
    nan_keys = [k for k, v in data.items() if isinstance(v, float) and (v != v)]
    if nan_keys:
        raise ValidationError(f"NaN values found in columns: {', '.join(nan_keys)}")


def validate_inf(data: Dict[str, Any]) -> None:
    """Raise ValidationError if any numeric value is infinite."""
    inf_keys = [
        k
        for k, v in data.items()
        if isinstance(v, float) and (v == float("inf") or v == float("-inf"))
    ]
    if inf_keys:
        raise ValidationError(
            f"Infinite values found in columns: {', '.join(inf_keys)}"
        )


def validate_range(
    data: Dict[str, Any], ranges: Dict[str, Tuple[float, float]]
) -> None:
    """Validate that numeric values fall within provided (min, max) ranges."""
    out_of_range = []
    for key, (min_val, max_val) in ranges.items():
        if key not in data:
            continue
        val = data[key]
        if isinstance(val, (int, float)):
            if not (min_val <= val <= max_val):
                out_of_range.append(
                    f"{key} (value {val} not in [{min_val}, {max_val}])"
                )
    if out_of_range:
        raise ValidationError("Out of range values: " + ", ".join(out_of_range))


def validate_numeric(data: Dict[str, Any], numeric_keys: List[str]) -> None:
    """Raise ValidationError if any of the ``numeric_keys`` are not int or float."""
    non_numeric = [
        k for k in numeric_keys if k in data and not isinstance(data[k], (int, float))
    ]
    if non_numeric:
        raise ValidationError(
            f"Non‑numeric values in columns: {', '.join(non_numeric)}"
        )


def validate_empty_strings(data: Dict[str, Any], string_keys: List[str]) -> None:
    """Raise ValidationError if any of the ``string_keys`` have empty string values."""
    empty_keys = [
        k
        for k in string_keys
        if k in data and isinstance(data[k], str) and data[k].strip() == ""
    ]
    if empty_keys:
        raise ValidationError(
            f"Empty string values in columns: {', '.join(empty_keys)}"
        )


def validate_columns(data: Dict[str, Any], allowed: List[str]) -> None:
    """Raise ValidationError if ``data`` contains keys not in ``allowed``."""
    extra = [k for k in data.keys() if k not in allowed]
    if extra:
        raise ValidationError(f"Unexpected columns: {', '.join(extra)}")
def validate_feature_dict(data: Dict[str, Any]) -> None:
    """Validate a feature dictionary.

    Currently this is a no‑op placeholder that can be expanded in the
    future. It raises ``ValidationError`` if ``data`` is not a ``dict``.
    """
    if not isinstance(data, dict):
        raise ValidationError("Feature data must be a dictionary")
    # No further checks for now – placeholder for richer validation.
