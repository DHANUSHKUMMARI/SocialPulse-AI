import os
import pytest
from unittest import mock
from sqlalchemy.exc import OperationalError
from sqlalchemy import create_engine
from social_pulse_ai.warehouse.loader import _is_retryable

# Helper to construct OperationalError with a mocked DBAPI exception
def make_operational_error(sqlstate: str, message: str = ""):
    # Create a dummy DBAPI exception with a pgcode attribute
    class DummyOrig:
        def __init__(self, code):
            self.pgcode = code
    dummy = DummyOrig(sqlstate)
    # OperationalError signature: statement, params, orig
    return OperationalError(statement=None, params=None, orig=dummy)

@pytest.mark.parametrize(
    "sqlstate,expected",
    [
        ("40001", True),   # serialization_failure
        ("40P01", True),   # deadlock_detected
        ("55P03", True),   # lock_not_available
        ("23505", False),  # unique_violation – not retryable
    ],
)
def test_is_retryable_sqlstate(sqlstate, expected):
    exc = make_operational_error(sqlstate)
    assert _is_retryable(exc) == expected

# Test fallback keyword detection
@pytest.mark.parametrize(
    "msg,expected",
    [
        ("deadlock detected while trying to acquire lock", True),
        ("connection reset by peer", True),
        ("temporary", True),  # covered by fallback in _is_retryable when orig is None
        ("some unrelated error", False),
    ],
)
def test_is_retryable_keyword(msg, expected):
    # Create an OperationalError without orig
    exc = OperationalError(statement=None, params=None, orig=None)
    exc.args = (msg,)
    assert _is_retryable(exc) == expected
