"""Unit tests for structured academic plan validation results."""

from dataclasses import FrozenInstanceError

import pytest

from models.validation_result import (
    ValidationIssueType,
    ValidationIssue,
    ValidationResult
)

def test_issue_type_value():
    """Verify that issue types have consistent string values."""
    assert (
        ValidationIssueType.MISSING_PREREQUISITE.value
        == "missing_prerequisite"
    )


def test_validation_issue_creation(prerequisite_issue):
    """Verify that validation issue attributes are initialized."""
    assert (
        prerequisite_issue.issue_type
        == ValidationIssueType.MISSING_PREREQUISITE
    )
    assert prerequisite_issue.message == "MCS-301 requires MCS-102."
    assert prerequisite_issue.course_id == "MCS-301"
    assert prerequisite_issue.year == 2027
    assert prerequisite_issue.semester == "Fall"


def test_optional_issue_attributes():
    """Verify that optional attributes default to None."""
    issue = ValidationIssue(
        issue_type=ValidationIssueType.STUDENT_MISMATCH,
        message="Student IDs do not match."
    )

    assert issue.course_id is None
    assert issue.year is None
    assert issue.semester is None
    assert issue.requirement_id is None
    assert issue.program_id is None


def test_validation_issue_equality(prerequisite_issue):
    """Verify that equivalent dataclasses compare equally."""
    issue = ValidationIssue(
        issue_type=ValidationIssueType.MISSING_PREREQUISITE,
        message="MCS-301 requires MCS-102.",
        course_id="MCS-301",
        year=2027,
        semester="Fall"
    )

    assert issue == prerequisite_issue


def test_validation_issue_immutability(prerequisite_issue):
    """Verify that validation issues cannot be modified."""
    with pytest.raises(FrozenInstanceError):
        prerequisite_issue.message = "Modified message."


def test_requirement_issue_attributes():
    """Verify that issues can identify academic requirements."""
    issue = ValidationIssue(
        issue_type=ValidationIssueType.UNSATISFIED_REQUIREMENT,
        message="Core requirement is not satisfied.",
        requirement_id="CS-CORE",
        program_id="CS-MAJOR"
    )

    assert issue.requirement_id == "CS-CORE"
    assert issue.program_id == "CS-MAJOR"

def test_empty_validation_result(empty_validation_result):
    """Verify that an empty result is valid."""
    assert empty_validation_result.is_valid
    assert empty_validation_result.get_issue_count() == 0
    assert empty_validation_result.get_all_issues() == []


def test_add_issue(empty_validation_result, prerequisite_issue):
    """Verify that a validation issue can be recorded."""
    empty_validation_result.add_issue(prerequisite_issue)

    assert empty_validation_result.get_issue_count() == 1
    assert not empty_validation_result.is_valid


def test_add_invalid_issue(empty_validation_result):
    """Verify that invalid issue objects are rejected."""
    with pytest.raises(TypeError):
        empty_validation_result.add_issue("Invalid issue")

    assert empty_validation_result.is_valid


def test_multiple_issue_categories(populated_validation_result):
    """Verify that issues from multiple categories are counted."""
    assert populated_validation_result.get_issue_count() == 2
    assert not populated_validation_result.is_valid


def test_multiple_issues_same_type(
    empty_validation_result, prerequisite_issue
):
    """Verify that multiple issues can share the same category."""
    second_issue = ValidationIssue(
        issue_type=ValidationIssueType.MISSING_PREREQUISITE,
        message="MCS-102 requires MCS-101.",
        course_id="MCS-102"
    )

    empty_validation_result.add_issue(prerequisite_issue)
    empty_validation_result.add_issue(second_issue)

    assert empty_validation_result.get_issue_count() == 2

    assert empty_validation_result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    ) == [prerequisite_issue, second_issue]


def test_dynamic_validity(
    empty_validation_result, prerequisite_issue
):
    """Verify that validity changes when an issue is added."""
    assert empty_validation_result.is_valid

    empty_validation_result.add_issue(prerequisite_issue)

    assert not empty_validation_result.is_valid

def test_get_issues_by_type(
    populated_validation_result, prerequisite_issue
):
    """Verify that issues can be filtered by category."""
    issues = populated_validation_result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    assert issues == [prerequisite_issue]


def test_get_missing_issue_type(populated_validation_result):
    """Verify that an unused category returns an empty list."""
    issues = populated_validation_result.get_issues_by_type(
        ValidationIssueType.UNKNOWN_COURSE
    )

    assert issues == []


def test_get_all_issues(
    populated_validation_result,
    prerequisite_issue,
    duplicate_issue
):
    """Verify that issues from all categories are retrieved."""
    assert populated_validation_result.get_all_issues() == [
        prerequisite_issue,
        duplicate_issue
    ]


def test_filtered_list_independence(populated_validation_result):
    """Verify that modifying a filtered list preserves internal data."""
    issues = populated_validation_result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    issues.clear()

    assert populated_validation_result.get_issue_count() == 2


def test_combined_list_independence(populated_validation_result):
    """Verify that modifying the combined list preserves internal data."""
    issues = populated_validation_result.get_all_issues()

    issues.clear()

    assert populated_validation_result.get_issue_count() == 2


def test_grouped_issue_order(
    populated_validation_result, prerequisite_issue, duplicate_issue
):
    """Verify that issues are grouped by category."""
    second_issue = ValidationIssue(
        issue_type=ValidationIssueType.MISSING_PREREQUISITE,
        message="Another prerequisite is missing."
    )

    populated_validation_result.add_issue(second_issue)

    assert populated_validation_result.get_all_issues() == [
        prerequisite_issue,
        second_issue,
        duplicate_issue
    ]