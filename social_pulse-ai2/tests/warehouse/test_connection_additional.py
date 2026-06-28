# -*- coding: utf-8 -*-
"""Additional tests for the connection module to increase coverage.
These tests cover the session context manager and unsupported driver handling.
"""

import pytest
from sqlalchemy import text
from social_pulse_ai.warehouse import connection


def test_get_session_context_manager(monkeypatch):
    """Ensure get_session can be used as a context manager and returns a session bound to the engine."""
    # Ensure no env vars interfere
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.delenv("WAREHOUSE_URL", raising=False)
    engine = connection.get_engine()
    with connection.get_session() as session:
        # The session should be bound to the same engine instance
        assert session.bind is engine
        # Simple query should succeed (no tables yet, just check connection)
        session.execute(text("SELECT 1"))


def test_unsupported_driver_raises(monkeypatch):
    """Setting an unsupported driver (e.g., MySQL) should raise an Exception."""
    monkeypatch.setenv("POSTGRES_URL", "mysql://user:pass@localhost/db")
    with pytest.raises(Exception) as excinfo:
        connection.get_engine()
    assert "Unsupported database URL" in str(excinfo.value)
