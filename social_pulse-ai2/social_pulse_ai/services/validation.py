"""Validation utilities for collector records.

All raw records are first validated against the unified Pydantic schema.
Invalid records are logged and returned separately so the collector can
reject them.
"""

from typing import List, Tuple

from pydantic import ValidationError

from ..schemas.post import PostSchema
from ..utils.logger import get_logger

_logger = get_logger("etl")


def validate_records(
    raw_records: List[dict],
) -> Tuple[List[dict], List[dict], List[str]]:
    """Validate a list of raw record dicts.

    Returns a tuple of ``(valid, rejected, error_messages)``.
    ``valid`` contains dictionaries that successfully parse into ``PostSchema``.
    ``rejected`` contains the original dictionaries that failed validation.
    ``error_messages`` is a list of human‑readable error strings for logging.
    """
    valid: List[dict] = []
    rejected: List[dict] = []
    errors: List[str] = []
    for rec in raw_records:
        try:
            PostSchema.parse_obj(rec)
            valid.append(rec)
        except ValidationError as exc:
            rejected.append(rec)
            err_msg = f"Record ID {rec.get('id', '<no id>')}: {exc.errors()}"
            errors.append(err_msg)
            _logger.warning(err_msg)
    return valid, rejected, errors
