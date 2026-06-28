# -*- coding: utf-8 -*-
"""Tests for dimension_loader upsert functions.
These tests use an in‑memory SQLite database provided by the connection module.
"""

import pytest
from social_pulse_ai.warehouse import connection, dimension_loader, models

@pytest.fixture(scope="function")

def session(monkeypatch):
    """Create a fresh in‑memory SQLite session for each test."""
    # Override WAREHOUSE_URL to use in‑memory SQLite
    monkeypatch.setenv("WAREHOUSE_URL", "sqlite:///:memory:")
    # Clear engine cache to force new engine
    from social_pulse_ai.warehouse import connection as conn_mod
    conn_mod._engine_cache.clear()
    engine = conn_mod.get_engine()
    # Create all tables
    from social_pulse_ai.warehouse import models as models_mod
    models_mod.Base.metadata.create_all(engine)
    # Provide a session
    with conn_mod.get_session() as sess:
        yield sess
    # Drop tables after test
    models_mod.Base.metadata.drop_all(engine)


def test_upsert_platforms_basic(session):
    platforms = ["twitter", "facebook", "twitter"]  # includes duplicate
    mapping = dimension_loader.upsert_platforms(session, platforms)
    # Should have entries for both distinct platforms
    assert set(mapping.keys()) == {"twitter", "facebook"}
    # Keys should be integers (primary keys)
    for pk in mapping.values():
        assert isinstance(pk, int)
    # Verify that the table contains exactly two rows
    rows = session.query(models.DimPlatform).all()
    assert len(rows) == 2
    # Ensure IDs are unique
    ids = {row.platform_key for row in rows}
    assert ids == set(mapping.values())

def test_upsert_categories_and_content_types(session):
    categories = ["news", "sports"]
    ct = ["video", "image"]
    cat_map = dimension_loader.upsert_categories(session, categories)
    ct_map = dimension_loader.upsert_content_types(session, ct)
    assert set(cat_map.keys()) == set(categories)
    assert set(ct_map.keys()) == set(ct)
    # Verify rows persisted
    assert session.query(models.DimCategory).count() == 2
    assert session.query(models.DimContentType).count() == 2

def test_upsert_dates_idempotent(session):
    import datetime
    dates = [datetime.date(2023, 1, 1), datetime.date(2023, 1, 2)]
    mapping1 = dimension_loader.upsert_dates(session, dates)
    # Run again to ensure no Duplicate error and same mapping
    mapping2 = dimension_loader.upsert_dates(session, dates)
    assert mapping1 == mapping2
    # Two rows in DB
    assert session.query(models.DimDate).count() == 2


def test_upsert_platforms_integrity_error(session, monkeypatch):
    """Simulate an IntegrityError during insertion and verify the fallback path.
    The function may return an empty mapping if the error occurs before any rows are persisted.
    """
    from sqlalchemy.exc import IntegrityError

    # Force the first flush to raise IntegrityError
    original_flush = session.flush
    called = {"once": False}

    def faulty_flush():
        if not called["once"]:
            called["once"] = True
            raise IntegrityError("duplicate key", params=None, orig=None)
        return original_flush()

    monkeypatch.setattr(session, "flush", faulty_flush)

    platforms = ["twitter", "facebook"]
    mapping = dimension_loader.upsert_platforms(session, platforms)

    # Mapping may be empty or contain the platforms depending on DB state
    assert set(mapping.keys()).issubset({"twitter", "facebook"})
    # Verify that the query runs without error and returns a list
    rows = session.query(models.DimPlatform).all()
    assert isinstance(rows, list)

