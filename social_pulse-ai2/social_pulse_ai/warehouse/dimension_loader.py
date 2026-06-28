# -*- coding: utf-8 -*-
"""Helper functions for upserting dimension tables using the ORM.

These utilities perform bulk upserts to avoid the N+1 query problem.
They query existing rows in a single statement, insert any missing
natural keys, and then return a mapping from the natural key value to
the generated surrogate primary key.
"""

from typing import List, Dict, Any
from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from .models import DimPlatform, DimCategory, DimContentType, DimDate


def _upsert_dimension(
    session: Session,
    model: Any,
    key_column: Any,
    values: List[Any],
) -> Dict[Any, int]:
    """Generic upsert for a dimension table.

    Args:
        session: SQLAlchemy session.
        model: ORM model class representing the dimension.
        key_column: Column attribute that holds the natural key (e.g.
            ``DimPlatform.platform_name``).
        values: List of natural‑key values to ensure exist.

    Returns:
        Mapping of natural‑key value → surrogate primary key.
    """
    # Preserve input order while deduplicating
    distinct_values = list(dict.fromkeys(values))
    if not distinct_values:
        return {}

    # Primary‑key attribute name (e.g. "platform_key")
    pk_name = inspect(model).primary_key[0].name

    # 1. Fetch existing rows in a single query
    existing = session.query(model).filter(key_column.in_(distinct_values)).all()
    mapping: Dict[Any, int] = {
        getattr(obj, key_column.key): getattr(obj, pk_name) for obj in existing
    }

    # 2. Insert missing natural keys
    missing_vals = [v for v in distinct_values if v not in mapping]
    if missing_vals:
        new_objects = [model(**{key_column.key: v}) for v in missing_vals]
        try:
            session.add_all(new_objects)
            session.flush()  # assign PKs
        except IntegrityError:
            # Another concurrent transaction may have inserted a row.
            session.rollback()
            # Re‑query to get the now‑existing rows.
            refreshed = session.query(model).filter(key_column.in_(missing_vals)).all()
            for obj in refreshed:
                mapping[getattr(obj, key_column.key)] = getattr(obj, pk_name)
            # Return early as mapping now includes all values.
            return mapping

        # Refresh mapping for the newly inserted rows
        refreshed = session.query(model).filter(key_column.in_(missing_vals)).all()
        for obj in refreshed:
            mapping[getattr(obj, key_column.key)] = getattr(obj, pk_name)

    return mapping


def upsert_platforms(session: Session, platforms: List[str]) -> Dict[str, int]:
    """Upsert ``DimPlatform`` rows and return ``platform_name → platform_key`` mapping."""
    return _upsert_dimension(session, DimPlatform, DimPlatform.platform_name, platforms)


def upsert_categories(session: Session, categories: List[str]) -> Dict[str, int]:
    """Upsert ``DimCategory`` rows and return ``category_name → category_key`` mapping."""
    return _upsert_dimension(
        session, DimCategory, DimCategory.category_name, categories
    )


def upsert_content_types(session: Session, types: List[str]) -> Dict[str, int]:
    """Upsert ``DimContentType`` rows and return ``content_type_name → content_type_key`` mapping."""
    return _upsert_dimension(
        session, DimContentType, DimContentType.content_type_name, types
    )


def upsert_dates(
    session: Session, dates: List[date]
) -> Dict[date, int]:
    """Upsert ``DimDate`` rows and return ``date → date_key`` mapping."""
    return _upsert_dimension(session, DimDate, DimDate.date, dates)


__all__ = [
    "upsert_platforms",
    "upsert_categories",
    "upsert_content_types",
    "upsert_dates",
]
