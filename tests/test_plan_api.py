"""Test academic plan management API endpoints."""

import pytest

from api.app import app
from api.dependencies import get_planning_service


@pytest.fixture
def saved_plan(api_client):
    """Generate and persist a plan in the isolated test database."""
    service = app.dependency_overrides[get_planning_service]()

    result = service.generate_plan(
        plan_id="TEST-PLAN",
        student_id="S001",
        program_ids=["FULL-CS"],
        start_year=2027,
        start_semester="Fall",
        save=True
    )

    assert result.is_successful

    return result.plan


def test_get_plan(api_client, saved_plan):
    """Verify a saved academic plan is returned."""
    response = api_client.get("/plans/TEST-PLAN")

    assert response.status_code == 200

    plan = response.json()

    assert plan["plan_id"] == "TEST-PLAN"
    assert plan["student_id"] == "S001"
    assert plan["total_credits"] == 16.0
    assert len(plan["semesters"]) == 3


def test_get_missing_plan(api_client):
    """Verify unknown plans return HTTP 404."""
    response = api_client.get("/plans/UNKNOWN")

    assert response.status_code == 404


def test_get_student_plans(api_client, saved_plan):
    """Verify plans belonging to a student are returned."""
    response = api_client.get("/students/S001/plans")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["plan_id"] == "TEST-PLAN"


def test_get_empty_student_plans(api_client):
    """Verify students without plans return an empty list."""
    response = api_client.get("/students/S001/plans")

    assert response.status_code == 200
    assert response.json() == []


def test_validate_plan(api_client, saved_plan):
    """Verify a saved plan can be validated."""
    response = api_client.post(
        "/plans/TEST-PLAN/validate",
        json={"program_ids": ["FULL-CS"]}
    )

    assert response.status_code == 200
    assert response.json()["is_valid"] is True
    assert response.json()["issue_count"] == 0


def test_validate_unknown_program(api_client, saved_plan):
    """Verify unknown degree programs are rejected."""
    response = api_client.post(
        "/plans/TEST-PLAN/validate",
        json={"program_ids": ["UNKNOWN"]}
    )

    assert response.status_code == 404


def test_delete_plan(api_client, saved_plan):
    """Verify a saved academic plan can be deleted."""
    response = api_client.delete("/plans/TEST-PLAN")

    assert response.status_code == 204

    retrieved = api_client.get("/plans/TEST-PLAN")

    assert retrieved.status_code == 404

    student = api_client.get("/students/S001")

    assert student.status_code == 200