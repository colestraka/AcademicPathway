"""Tests for academic plan generation results."""

import pytest

from models.plan_generation_result import PlanGenerationResult
from models.validation_result import ValidationResult

def test_generation_result_stores_plan(
    empty_academic_plan, empty_validation_result
):
    """Verify that the generated academic plan is stored."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        set()
    )

    assert result.plan is empty_academic_plan

def test_generation_result_stores_validation(
    empty_academic_plan, empty_validation_result
):
    """Verify that the validation result is stored."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        set()
    )

    assert result.validation_result is empty_validation_result

def test_generation_result_stores_unscheduled_courses(
    empty_academic_plan, empty_validation_result
):
    """Verify that unscheduled target course IDs are stored."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        {"MCS-102", "MCS-301"}
    )

    assert result.unscheduled_courses == {
        "MCS-102", "MCS-301"
    }

def test_generation_result_complete(
    empty_academic_plan, empty_validation_result
):
    """Verify completeness when no unscheduled targets remain."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        set()
    )

    assert result.is_complete is True

def test_generation_result_incomplete(
    empty_academic_plan, empty_validation_result
):
    """Verify incompleteness when unscheduled targets remain."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        {"MCS-301"}
    )

    assert result.is_complete is False

@pytest.mark.parametrize(
    "unscheduled_courses, valid, expected_success",
    [
        (set(), True, True),
        (set(), False, False),
        ({"MCS-301"}, True, False),
        ({"MCS-301"}, False, False)
    ]
)
def test_generation_result_success(
    empty_academic_plan,
    prerequisite_issue,
    unscheduled_courses,
    valid,
    expected_success
):
    """Verify success across completeness and validity combinations."""
    validation_result = ValidationResult()

    if not valid:
        validation_result.add_issue(prerequisite_issue)

    result = PlanGenerationResult(
        empty_academic_plan,
        validation_result,
        unscheduled_courses
    )

    assert result.is_successful is expected_success

def test_generation_result_defensive_copy(
    empty_academic_plan, empty_validation_result
):
    """Verify that the original unscheduled set is copied."""
    unscheduled_courses = {"MCS-301"}

    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        unscheduled_courses
    )

    unscheduled_courses.clear()

    assert result.unscheduled_courses == {"MCS-301"}
    assert not result.is_complete

def test_generation_result_dynamic_completeness(
    empty_academic_plan, empty_validation_result
):
    """Verify that completeness reflects the current unscheduled set."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        {"MCS-301"}
    )

    assert not result.is_complete

    result.unscheduled_courses.clear()

    assert result.is_complete
    assert result.is_successful

def test_generation_result_dynamic_validation(
    empty_academic_plan,
    empty_validation_result,
    prerequisite_issue
):
    """Verify that success reflects the current validation status."""
    result = PlanGenerationResult(
        empty_academic_plan,
        empty_validation_result,
        set()
    )

    assert result.is_successful

    empty_validation_result.add_issue(prerequisite_issue)

    assert result.is_complete
    assert not result.is_successful