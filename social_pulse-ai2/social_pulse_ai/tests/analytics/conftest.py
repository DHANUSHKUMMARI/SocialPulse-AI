"""Test fixtures for the analytics API.
Creates a FastAPI TestClient with a test API key.
"""

import os
import pytest
from fastapi.testclient import TestClient

import sys
import pathlib

sys.path.append(str(pathlib.Path(__file__).resolve().parents[3]))
from social_pulse_ai.analytics.main import app


@pytest.fixture(scope="function")
def client() -> TestClient:
    """Provide a TestClient instance for each test function."""
    # Ensure API key is set for the test environment
    os.environ["SOCIAL_PULSE_API_KEY"] = "test-key"
    return TestClient(app)
