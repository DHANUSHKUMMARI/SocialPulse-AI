"""Test authentication handling for the analytics API."""

import os


def test_missing_api_key(client):
    # Ensure no API key header is sent
    response = client.get("/api/v1/health")
    # Health endpoint does not require auth, so should be 200
    assert response.status_code == 200

    # Prediction endpoint requires auth
    response = client.post(
        "/api/v1/predict",
        json={"canonical_id": "id1", "platform": "test", "features": {}},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid authentication credentials"


def test_invalid_api_key(client):
    response = client.post(
        "/api/v1/predict",
        json={"canonical_id": "id1", "platform": "test", "features": {}},
        headers={"X-API-Key": "wrong-key"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid authentication credentials"


def test_valid_api_key(client):
    # Use the test key set in conftest (environment variable)
    response = client.post(
        "/api/v1/predict",
        json={"canonical_id": "id1", "platform": "test", "features": {}},
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    assert response.status_code == 200
    body = response.json()
    for key in ["prediction", "confidence", "model_version", "processing_time_ms"]:
        assert key in body
