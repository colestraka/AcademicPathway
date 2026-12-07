"""Test student management API endpoints."""

import pytest


@pytest.fixture
def student_payload() -> dict:
    """Provide valid student creation data."""
    return {
        "student_id": "API-001",
        "name": "API Test Student",
        "majors": ["Computer Science"],
        "minors": [],
        "completed_courses": ["MCS-101"],
        "graduation_year": 2029,
        "graduation_semester": "Spring",
        "min_credits_per_semester": 4,
        "max_credits_per_semester": 16
    }


def test_get_students(api_client):
    """Verify stored students are returned."""
    response = api_client.get("/students")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["student_id"] == "S001"


def test_get_student(api_client):
    """Verify individual student information is returned."""
    response = api_client.get("/students/S001")

    assert response.status_code == 200
    assert response.json()["student_id"] == "S001"


def test_create_student(api_client, student_payload):
    """Verify a new student is created and persisted."""
    response = api_client.post(
        "/students",
        json=student_payload
    )

    assert response.status_code == 201
    assert response.json()["student_id"] == "API-001"

    retrieved = api_client.get("/students/API-001")

    assert retrieved.status_code == 200
    assert retrieved.json()["name"] == student_payload["name"]


def test_create_duplicate_student(api_client, student_payload):
    """Verify duplicate student identifiers are rejected."""
    api_client.post("/students", json=student_payload)

    response = api_client.post(
        "/students",
        json=student_payload
    )

    assert response.status_code == 409


def test_invalid_credit_limits(api_client, student_payload):
    """Verify inconsistent credit limits are rejected."""
    student_payload["min_credits_per_semester"] = 20
    student_payload["max_credits_per_semester"] = 16

    response = api_client.post(
        "/students",
        json=student_payload
    )

    assert response.status_code == 422


def test_unknown_completed_course(api_client, student_payload):
    """Verify unknown completed courses are rejected."""
    student_payload["completed_courses"] = ["UNKNOWN"]

    response = api_client.post(
        "/students",
        json=student_payload
    )

    assert response.status_code == 422
    assert "Unknown completed courses" in response.json()["detail"]


def test_update_student(api_client, student_payload):
    """Verify student information can be replaced."""
    api_client.post("/students", json=student_payload)

    student_payload.pop("student_id")
    student_payload["name"] = "Updated Student"

    response = api_client.put(
        "/students/API-001",
        json=student_payload
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Student"

    retrieved = api_client.get("/students/API-001")

    assert retrieved.json()["name"] == "Updated Student"


def test_delete_student(api_client, student_payload):
    """Verify a student can be deleted."""
    api_client.post("/students", json=student_payload)

    response = api_client.delete("/students/API-001")

    assert response.status_code == 204
    assert response.content == b""

    retrieved = api_client.get("/students/API-001")

    assert retrieved.status_code == 404