"""Tests for academic plan optimization results."""

from dataclasses import FrozenInstanceError

import pytest

from models.academic_plan import AcademicPlan
from models.optimization_result import OptimizationResult
from models.plan_score import PlanScore
from models.validation_result import (
    ValidationIssue,
    ValidationIssueType,
    ValidationResult
)


@pytest.fixture
def optimization_plan() -> AcademicPlan:
    """Create an academic plan for result testing."""
    return AcademicPlan(
        plan_id="OPT-001",
        student_id="S001"
    )


@pytest.fixture
def optimization_score() -> PlanScore:
    """Create a sample optimization score."""
    return PlanScore(
        early_graduation_penalty=0.4,
        workload_balance_penalty=0.2,
        unnecessary_courses_penalty=0.5,
        unnecessary_credits_penalty=0.5,
        heavy_workload_penalty=0.3,
        graduation_date_penalty=0.6
    )


@pytest.fixture
def valid_validation() -> ValidationResult:
    """Create a validation result without issues."""
    return ValidationResult()


@pytest.fixture
def invalid_validation() -> ValidationResult:
    """Create a validation result containing an issue."""
    result = ValidationResult()

    result.add_issue(
        ValidationIssue(
            issue_type=ValidationIssueType.MISSING_PREREQUISITE,
            message="A required prerequisite is missing."
        )
    )

    return result


@pytest.fixture
def successful_result(
    optimization_plan,
    optimization_score,
    valid_validation
) -> OptimizationResult:
    """Create a successful completed optimization result."""
    return OptimizationResult(
        plan=optimization_plan,
        score=optimization_score,
        validation_result=valid_validation,
        states_explored=100,
        valid_plans_found=20,
        search_completed=True
    )

def test_optimization_result_initialization(
    successful_result,
    optimization_plan,
    optimization_score,
    valid_validation
):
    """Verify that all supplied attributes are retained."""
    assert successful_result.plan is optimization_plan
    assert successful_result.score is optimization_score

    assert (
        successful_result.validation_result
        is valid_validation
    )

    assert successful_result.states_explored == 100
    assert successful_result.valid_plans_found == 20
    assert successful_result.search_completed is True


def test_optimization_result_default_values():
    """Verify default search statistics."""
    result = OptimizationResult(
        plan=None,
        score=None,
        validation_result=None
    )

    assert result.states_explored == 0
    assert result.valid_plans_found == 0
    assert result.search_completed is False


def test_optimization_result_without_solution():
    """Verify that a missing solution can be represented."""
    result = OptimizationResult(
        plan=None,
        score=None,
        validation_result=None,
        states_explored=50,
        valid_plans_found=0,
        search_completed=True
    )

    assert result.plan is None
    assert result.score is None
    assert result.validation_result is None
    assert result.states_explored == 50
    assert result.valid_plans_found == 0

@pytest.mark.parametrize(
    "solution_found,search_completed,"
    "expected_success,expected_optimal",
    [
        (True, True, True, True),
        (True, False, True, False),
        (False, True, False, False),
        (False, False, False, False)
    ]
)
def test_optimization_outcomes(
    solution_found,
    search_completed,
    expected_success,
    expected_optimal,
    optimization_plan,
    optimization_score,
    valid_validation
):
    """Verify success and optimality for each search outcome."""
    result = OptimizationResult(
        plan=optimization_plan if solution_found else None,
        score=optimization_score if solution_found else None,
        validation_result=(
            valid_validation if solution_found else None
        ),
        states_explored=100,
        valid_plans_found=1 if solution_found else 0,
        search_completed=search_completed
    )

    assert result.is_successful is expected_success
    assert result.is_optimal is expected_optimal

@pytest.mark.parametrize(
    "has_plan,has_score,has_validation",
    [
        (False, False, False),
        (False, False, True),
        (False, True, False),
        (False, True, True),
        (True, False, False),
        (True, False, True),
        (True, True, False)
    ]
)
def test_incomplete_optimization_result(
    has_plan,
    has_score,
    has_validation,
    optimization_plan,
    optimization_score,
    valid_validation
):
    """Verify that incomplete results are unsuccessful."""
    result = OptimizationResult(
        plan=optimization_plan if has_plan else None,
        score=optimization_score if has_score else None,
        validation_result=(
            valid_validation if has_validation else None
        ),
        search_completed=True
    )

    assert result.is_successful is False
    assert result.is_optimal is False

@pytest.mark.parametrize(
    "search_completed",
    [True, False]
)
def test_invalid_plan_is_unsuccessful(
    search_completed,
    optimization_plan,
    optimization_score,
    invalid_validation
):
    """Verify that invalid plans cannot be successful."""
    result = OptimizationResult(
        plan=optimization_plan,
        score=optimization_score,
        validation_result=invalid_validation,
        states_explored=100,
        valid_plans_found=0,
        search_completed=search_completed
    )

    assert result.is_successful is False
    assert result.is_optimal is False

@pytest.mark.parametrize(
    "attribute,value",
    [
        ("plan", None),
        ("score", None),
        ("validation_result", None),
        ("states_explored", 500),
        ("valid_plans_found", 200),
        ("search_completed", False)
    ]
)
def test_optimization_result_is_immutable(
    successful_result,
    attribute,
    value
):
    """Verify that result attributes cannot be reassigned."""
    with pytest.raises(FrozenInstanceError):
        setattr(successful_result, attribute, value)

def test_equal_optimization_results(
    optimization_plan,
    optimization_score,
    valid_validation
):
    """Verify equality for identical result attributes."""
    first = OptimizationResult(
        plan=optimization_plan,
        score=optimization_score,
        validation_result=valid_validation,
        states_explored=100,
        valid_plans_found=20,
        search_completed=True
    )

    second = OptimizationResult(
        plan=optimization_plan,
        score=optimization_score,
        validation_result=valid_validation,
        states_explored=100,
        valid_plans_found=20,
        search_completed=True
    )

    assert first == second


@pytest.mark.parametrize(
    "attribute,value",
    [
        ("states_explored", 200),
        ("valid_plans_found", 30),
        ("search_completed", False)
    ]
)
def test_different_optimization_results(
    successful_result,
    attribute,
    value
):
    """Verify inequality when search statistics differ."""
    from dataclasses import replace

    modified_result = replace(
        successful_result,
        **{attribute: value}
    )

    assert successful_result != modified_result

@pytest.mark.parametrize(
    "hits,misses,expected",
    [
        (0, 0, 0.0),
        (0, 10, 0.0),
        (10, 0, 100.0),
        (5, 5, 50.0)
    ]
)
def test_cache_hit_rate(hits, misses, expected):
    """Verify cache hit rate calculations."""
    result = OptimizationResult(
        plan=None,
        score=None,
        validation_result=None,
        cache_hits=hits,
        cache_misses=misses
    )

    assert result.cache_hit_rate == pytest.approx(expected)