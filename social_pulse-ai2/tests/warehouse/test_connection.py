# -*- coding: utf-8 -*-
"""Tests for social_pulse_ai.warehouse.connection module.
Covers:
- Missing env vars → fallback to default SQLite
- POSTGRES_URL overrides WAREHOUSE_URL
- Engine caching (same engine instance returned)
- Valid SQLite and PostgreSQL URL parsing (SQLAlchemy dialect check)
"""

import pytest
from sqlalchemy import inspect
from social_pulse_ai.warehouse import connection

@pytest.fixture(autouse=True)
def clear_env(monkeypatch):
    """Ensure no env vars interfere with tests."""
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.delenv("WAREHOUSE_URL", raising=False)
    yield

def test_default_fallback_to_sqlite():
    engine = connection.get_engine()
    assert engine.url.drivername == "sqlite"
    # Default DB file name defined in connection.py
    assert engine.url.database == "warehouse.db"

def test_warehouse_url_used_when_no_postgres(monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", "sqlite:///custom.db")
    engine = connection.get_engine()
    assert engine.url.drivername == "sqlite"
    assert engine.url.database == "custom.db"

def test_postgres_url_precedence(monkeypatch):
    monkeypatch.setenv("POSTGRES_URL", "postgresql://user:pass@localhost:5432/testdb")
    monkeypatch.setenv("WAREHOUSE_URL", "sqlite:///should_not_be_used.db")
    engine = connection.get_engine()
    assert engine.url.drivername == "postgresql"
    assert engine.url.username == "user"
    assert engine.url.password == "pass"
    assert engine.url.host == "localhost"
    assert engine.url.port == 5432
    assert engine.url.database == "testdb"

def test_engine_caching():
    first = connection.get_engine()
    second = connection.get_engine()
    assert first is second

def test_invalid_url_raises(monkeypatch):
    monkeypatch.setenv("POSTGRES_URL", "not-a-valid-url")
    with pytest.raises(Exception):
        connection.get_engine()
