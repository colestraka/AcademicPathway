"""Test academic plan generation and optimization endpoints."""

import pytest


@pytest.fixture
def planning_payload() -> dict:
    """Provide a valid academic planning request."""
    return {
        "plan_id": "API-PLAN-001",
        "student_id": "S001",
        "program_ids": ["FULL-CS"],
        "start_year": 2027,
        "start_semester": "Fall",
        "save": False
    }


def test_generate_plan(api_client, planning_payload):
    """Verify the API generates a successful academic plan."""
    response = api_client.post(
        "/plans/generate",
        json=planning_payload
    )

    assert response.status_code == 200

    result = response.json()

    assert result["is_successful"] is True
    assert result["is_complete"] is True
    assert result["unscheduled_courses"] == []
    assert result["validation_result"]["is_valid"] is True
    assert result["plan"]["total_credits"] == 16.0


def test_generate_and_save_plan(api_client, planning_payload):
    """Verify generated plans can be persisted and retrieved."""
    planning_payload["save"] = True

    response = api_client.post(
        "/plans/generate",
        json=planning_payload
    )

    assert response.status_code == 200
    assert response.json()["is_successful"] is True

    retrieved = api_client.get("/plans/API-PLAN-001")

    assert retrieved.status_code == 200
    assert retrieved.json()["total_credits"] == 16.0


def test_optimize_plan(api_client, planning_payload):
    """Verify optimization returns a valid plan and score."""
    response = api_client.post(
        "/plans/optimize",
        json=planning_payload
    )

    assert response.status_code == 200

    result = response.json()

    assert result["is_successful"] is True
    assert result["is_optimal"] is True
    assert result["search_completed"] is True
    assert result["states_explored"] > 0
    assert result["valid_plans_found"] > 0
    assert 0 <= result["score"]["weighted_score"] <= 1


def test_optimize_with_custom_preferences(
    api_client,
    planning_payload
):
    """Verify custom optimization preferences are accepted."""
    planning_payload["preferences"] = {
        "early_graduation_weight": 5,
        "workload_balance_weight": 0,
        "unnecessary_courses_weight": 0,
        "unnecessary_credits_weight": 0,
        "heavy_workload_weight": 0,
        "graduation_date_weight": 0
    }

    response = api_client.post(
        "/plans/optimize",
        json=planning_payload
    )

    assert response.status_code == 200

    result = response.json()

    assert result["is_successful"] is True

    score = result["score"]

    assert score["weighted_score"] == pytest.approx(
        score["early_graduation_penalty"]
    )


def test_generate_unknown_student(api_client, planning_payload):
    """Verify unknown students are rejected."""
    planning_payload["student_id"] = "UNKNOWN"

    response = api_client.post(
        "/plans/generate",
        json=planning_payload
    )

    assert response.status_code == 404


def test_generate_duplicate_plan(api_client, planning_payload):
    """Verify duplicate saved plan identifiers are rejected."""
    planning_payload["save"] = True

    first_response = api_client.post(
        "/plans/generate",
        json=planning_payload
    )

    assert first_response.status_code == 200
    assert first_response.json()["is_successful"] is True

    response = api_client.post(
        "/plans/generate",
        json=planning_payload
    )

    assert response.status_code == 409


def test_invalid_optimization_preferences(
    api_client,
    planning_payload
):
    """Verify optimization weights outside the allowed range fail."""
    planning_payload["preferences"] = {
        "early_graduation_weight": 6
    }

    response = api_client.post(
        "/plans/optimize",
        json=planning_payload
    )

    assert response.status_code == 422


def test_optimization_state_budget(api_client, planning_payload):
    """Verify optimization respects its search state budget."""
    planning_payload["max_states"] = 1

    response = api_client.post(
        "/plans/optimize",
        json=planning_payload
    )

    assert response.status_code == 200

    result = response.json()

    assert result["states_explored"] == 1
    assert result["search_completed"] is False
    assert result["is_optimal"] is False