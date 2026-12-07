"""Test the basic Academic Pathway API endpoints."""

from fastapi.testclient import TestClient

from api.app import app


client = TestClient(app)


def test_root_endpoint():
    """Verify the root endpoint returns application information."""
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "application": "Academic Pathway Optimizer",
        "version": "1.0.0",
        "status": "running"
    }


def test_health_endpoint():
    """Verify the health endpoint responds successfully."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_unknown_endpoint():
    """Verify unknown endpoints return HTTP 404."""
    response = client.get("/unknown")

    assert response.status_code == 404


def test_openapi_documentation():
    """Verify the API exposes its OpenAPI specification."""
    response = client.get("/openapi.json")

    assert response.status_code == 200

    specification = response.json()

    assert specification["info"]["title"] == (
        "Academic Pathway Optimizer API"
    )

    assert "/health" in specification["paths"]