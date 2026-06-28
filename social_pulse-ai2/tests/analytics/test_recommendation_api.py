import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from social_pulse_ai.main import app  # Assuming the FastAPI app is instantiated in main.py

client = TestClient(app)

# Helper to replace the FeatureStore instance used in the router
def _mock_feature_store(post_data):
    mock_store = MagicMock()
    mock_store.get.return_value = post_data
    return mock_store


@pytest.fixture
def feature_store_patch():
    with patch('social_pulse_ai.analytics.api.routes.recommendation.feature_store', new_callable=lambda: _mock_feature_store({"id": "test123", "confidence": 0.92, "content": "Test content", "platform": "instagram"})) as mock_store:
        yield mock_store


def test_get_recommendation_success(feature_store_patch):
    response = client.get('/recommendations/test123', headers={"X-API-Key": "test-key"})
    assert response.status_code == 200
    data = response.json()
    # Verify required fields are present
    for key in ["action", "platform", "best_time", "hashtags", "confidence", "reason"]:
        assert key in data
    # Platform should be normalized to title case
    assert data["platform"] == "Instagram"
    assert 0.0 <= data["confidence"] <= 1.0


def test_get_recommendation_not_found():
    # Patch FeatureStore to return None for unknown post
    with patch('social_pulse_ai.analytics.api.routes.recommendation.feature_store.get', return_value=None):
        response = client.get('/recommendations/unknown', headers={"X-API-Key": "test-key"})
        assert response.status_code == 404
        assert response.json()["detail"] == "Post not found"
