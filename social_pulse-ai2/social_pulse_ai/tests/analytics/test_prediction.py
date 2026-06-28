"""Test prediction endpoints for the analytics API."""

import os


def test_single_prediction(client):
    response = client.post(
        "/api/v1/predict",
        json={"canonical_id": "id1", "platform": "test", "features": {}},
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    assert response.status_code == 200
    body = response.json()
    for key in ["prediction", "confidence", "model_version", "processing_time_ms"]:
        assert key in body


def test_batch_prediction_valid(client):
    payload = [
        {"canonical_id": "id1", "platform": "test", "features": {}},
        {"canonical_id": "id2", "platform": "test", "features": {}},
    ]
    response = client.post(
        "/api/v1/batch-predict",
        json=payload,
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    assert response.status_code == 200
    body = response.json()
    assert "predictions" in body
    assert len(body["predictions"]) == len(payload)
    for pred in body["predictions"]:
        for key in ["prediction", "confidence", "model_version", "processing_time_ms"]:
            assert key in pred


def test_batch_prediction_empty(client):
    response = client.post(
        "/api/v1/batch-predict",
        json=[],
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    # Empty batch is allowed and returns empty predictions list
    assert response.status_code == 200
    body = response.json()
    assert body["predictions"] == []


def test_batch_prediction_oversized(client):
    # Generate a payload larger than MAX_BATCH_SIZE (default 1000)
    oversized = [
        {"canonical_id": str(i), "platform": "test", "features": {}}
        for i in range(1001)
    ]
    response = client.post(
        "/api/v1/batch-predict",
        json=oversized,
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    assert response.status_code == 400
    assert "Maximum batch size" in response.json()["detail"]


def test_batch_prediction_malformed(client):
    # Missing required field 'canonical_id'
    malformed = [{"platform": "test", "features": {}}]
    response = client.post(
        "/api/v1/batch-predict",
        json=malformed,
        headers={"X-API-Key": os.getenv("SOCIAL_PULSE_API_KEY", "test-key")},
    )
    # Validation error from FastAPI/Pydantic
    assert response.status_code == 422
