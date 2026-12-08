"""Tests for academic planning algorithm comparisons."""

import pytest

from database.connection import DatabaseManager
from database_demo import seed_database
from services.academic_planning_service import AcademicPlanningService
from models.optimization_preferences import OptimizationPreferences
from main import create_degree_program

@pytest.fixture
def service(tmp_path):
    """Create an isolated planning service with demonstration data."""
    database = DatabaseManager(tmp_path / "comparison.db")
    database.initialize_database()

    planning_service = AcademicPlanningService(database)
    seed_database(planning_service)

    return planning_service


@pytest.fixture
def comparison_configuration(service):
    """Provide shared inputs for algorithm comparisons."""
    program = create_degree_program()

    return {
        "plan_id": "COMPARISON-001",
        "student_id": "S001",
        "program_ids": [program.program_id],
        "start_year": 2027,
        "start_semester": "Spring"
    }

def test_compare_plans_successful(
    service,
    comparison_configuration
):
    """Both algorithms should produce successful plans."""
    result = service.compare_plans(
        **comparison_configuration
    )

    assert result.greedy_result.is_successful
    assert result.optimized_result.is_successful
    assert result.greedy_score is not None
    assert result.optimized_result.score is not None

def test_score_improvement(
    service,
    comparison_configuration
):
    """Improvement should reflect the weighted scores."""
    result = service.compare_plans(
        **comparison_configuration
    )

    greedy = result.greedy_score.calculate_weighted_score(
        result.preferences
    )

    optimized = (
        result.optimized_result.score.calculate_weighted_score(
            result.preferences
        )
    )

    expected = (greedy - optimized) / greedy * 100

    assert result.score_improvement == pytest.approx(expected)

def test_zero_weight_preferences(
    service,
    comparison_configuration
):
    """Zero-weight preferences should not cause division by zero."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    result = service.compare_plans(
        **comparison_configuration,
        preferences=preferences
    )

    assert result.greedy_result.is_successful
    assert result.optimized_result.is_successful
    assert result.score_improvement is None

def test_comparison_search_limit(
    service,
    comparison_configuration
):
    """An incomplete optimization should be handled safely."""
    result = service.compare_plans(
        **comparison_configuration,
        max_states=1
    )

    assert result.greedy_result.is_successful
    assert not result.optimized_result.search_completed
    assert not result.optimized_result.is_successful
    assert result.score_improvement is None

def test_comparison_does_not_save_plans(
    service,
    comparison_configuration
):
    """Comparisons should not modify saved academic plans."""
    before = service.plan_repository.get_plans_by_student(
        "S001"
    )

    service.compare_plans(
        **comparison_configuration
    )

    after = service.plan_repository.get_plans_by_student(
        "S001"
    )

    assert len(before) == len(after)