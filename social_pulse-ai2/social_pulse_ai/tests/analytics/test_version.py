"""Test the version endpoint."""


def test_version(client):
    response = client.get("/api/v1/version")
    assert response.status_code == 200
    body = response.json()
    for key in [
        "application",
        "version",
        "api_version",
        "environment",
        "model_version",
    ]:
        assert key in body
