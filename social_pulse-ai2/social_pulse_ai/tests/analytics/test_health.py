"""Test the health endpoint."""


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in ("healthy", "degraded")
    assert "database" in body
    assert "version" in body
    assert "environment" in body
    assert "timestamp" in body
