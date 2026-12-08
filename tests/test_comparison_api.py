"""Tests for the academic plan comparison API endpoint."""

import pytest

from fastapi.testclient import TestClient

from api.app import app
from api.dependencies import get_planning_service
from database.connection import DatabaseManager
from database_demo import seed_database
from main import create_degree_program
from services.academic_planning_service import AcademicPlanningService


@pytest.fixture
def client(tmp_path):
    """Create an API client backed by an isolated database."""
    database = DatabaseManager(tmp_path / "comparison_api.db")
    database.initialize_database()

    service = AcademicPlanningService(database)
    seed_database(service)

    app.dependency_overrides[get_planning_service] = lambda: service

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_planning_service, None)


@pytest.fixture
def payload():
    """Create a valid comparison request."""
    return {
        "plan_id": "COMPARISON-001",
        "student_id": "S001",
        "program_ids": [
            create_degree_program().program_id
        ],
        "start_year": 2027,
        "start_semester": "Spring",
        "save": False,
        "max_states": 100000
    }


def test_compare_plans(client, payload):
    """Return both planning results and their scores."""
    response = client.post("/plans/compare", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["greedy_result"]["is_successful"]
    assert data["optimized_result"]["is_successful"]
    assert data["greedy_score"] is not None
    assert data["optimized_result"]["score"] is not None
    assert data["score_improvement"] is not None


def test_comparison_rejects_saving(client, payload):
    """Reject attempts to automatically save comparison plans."""
    payload["save"] = True

    response = client.post("/plans/compare", json=payload)

    assert response.status_code == 422


def test_comparison_unknown_program(client, payload):
    """Reject requests containing unknown degree programs."""
    payload["program_ids"] = ["UNKNOWN-PROGRAM"]

    response = client.post("/plans/compare", json=payload)

    assert response.status_code == 404