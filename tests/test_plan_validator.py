"""Tests for academic plan validation."""

import pytest

from algorithms.plan_validator import PlanValidator
from models.course import Course
from models.semester_plan import SemesterPlan
from models.validation_result import ValidationIssueType

def test_validator_creation(validator, requirement_catalog):
    """Verify that the validator stores its course catalog."""
    assert validator.catalog is requirement_catalog


def test_invalid_catalog():
    """Verify that an invalid catalog raises a TypeError."""
    with pytest.raises(TypeError):
        PlanValidator(None)


def test_valid_academic_plan(
    validator,
    populated_academic_plan,
    planning_student,
    degree_program
):
    """Verify that a valid academic plan passes validation."""
    result = validator.validate(
        populated_academic_plan,
        planning_student,
        [degree_program]
    )

    assert result.is_valid
    assert result.get_issue_count() == 0


def test_empty_plan_without_requirements(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that an empty plan has no scheduling violations."""
    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid

def test_student_mismatch(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that mismatched student IDs are detected."""
    planning_student.student_id = "S999"

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.STUDENT_MISMATCH
    )

    assert not result.is_valid
    assert len(issues) == 1


def test_matching_student(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that matching student IDs produce no issue."""
    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert not result.get_issues_by_type(
        ValidationIssueType.STUDENT_MISMATCH
    )

def test_semester_after_graduation(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that semesters after graduation are rejected."""
    semester = SemesterPlan(2029, "Spring", 0.0, 16.0)
    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.GRADUATION_DEADLINE
    )

    assert len(issues) == 1
    assert issues[0].year == 2029
    assert issues[0].semester == "Spring"


def test_semester_at_graduation(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that the graduation semester itself is allowed."""
    semester = SemesterPlan(2028, "Fall", 0.0, 16.0)
    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid


def test_same_year_after_spring_graduation(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that Fall follows Spring within the same year."""
    planning_student.graduation_semester = "Spring"

    semester = SemesterPlan(2028, "Fall", 0.0, 16.0)
    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert len(result.get_issues_by_type(
        ValidationIssueType.GRADUATION_DEADLINE
    )) == 1

def test_below_minimum_credits(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that insufficient semester credits are detected."""
    semester = SemesterPlan(2027, "Fall", 8.0, 16.0)
    semester.add_course(cs1)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.INVALID_CREDIT_LOAD
    )

    assert len(issues) == 1
    assert issues[0].year == 2027
    assert issues[0].semester == "Fall"


def test_above_maximum_credits(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    discrete_math
):
    """Verify that excessive semester credits are detected."""
    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)

    semester.add_course(cs1)
    semester.add_course(discrete_math)

    # Simulate a credit limit changing after courses were added.
    semester.max_credits = 4.0

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert len(result.get_issues_by_type(
        ValidationIssueType.INVALID_CREDIT_LOAD
    )) == 1


def test_valid_credit_load(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    discrete_math
):
    """Verify that a credit load within the limits is accepted."""
    semester = SemesterPlan(2027, "Fall", 8.0, 16.0)

    semester.add_course(cs1)
    semester.add_course(discrete_math)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid

def test_unknown_course(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that courses missing from the catalog are detected."""
    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)
    semester.add_course(cs1)

    empty_academic_plan.add_semester(semester)

    # Simulate a course being removed after planning.
    validator.catalog.remove_course(cs1.course_id)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.UNKNOWN_COURSE
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs1.course_id


def test_course_unavailable(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that changes in course availability are detected."""
    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)
    semester.add_course(cs1)

    empty_academic_plan.add_semester(semester)

    # Simulate a change in course availability.
    cs1.offered_semesters = ["Spring"]

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.COURSE_UNAVAILABLE
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs1.course_id


def test_available_course(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that available courses produce no issues."""
    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)
    semester.add_course(cs1)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid

def test_duplicate_course(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that courses scheduled twice are detected."""
    fall = SemesterPlan(2027, "Fall", 0.0, 16.0)
    spring = SemesterPlan(2028, "Spring", 0.0, 16.0)

    fall.add_course(cs1)
    spring.add_course(cs1)

    empty_academic_plan.add_semester(fall)
    empty_academic_plan.add_semester(spring)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.DUPLICATE_COURSE
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs1.course_id
    assert issues[0].year == 2028
    assert issues[0].semester == "Spring"


def test_already_completed_course(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that previously completed courses are detected."""
    planning_student.complete_course(cs1.course_id)

    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)
    semester.add_course(cs1)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.ALREADY_COMPLETED
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs1.course_id


def test_duplicate_and_completed_course(
    validator,
    empty_academic_plan,
    planning_student,
    cs1
):
    """Verify that independent violations are both recorded."""
    planning_student.complete_course(cs1.course_id)

    fall = SemesterPlan(2027, "Fall", 0.0, 16.0)
    spring = SemesterPlan(2028, "Spring", 0.0, 16.0)

    fall.add_course(cs1)
    spring.add_course(cs1)

    empty_academic_plan.add_semester(fall)
    empty_academic_plan.add_semester(spring)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert len(result.get_issues_by_type(
        ValidationIssueType.ALREADY_COMPLETED
    )) == 2

    assert len(result.get_issues_by_type(
        ValidationIssueType.DUPLICATE_COURSE
    )) == 1

    assert result.get_issue_count() == 3

def test_missing_prerequisite(
    validator,
    empty_academic_plan,
    planning_student,
    cs2
):
    """Verify that missing prerequisites are detected."""
    semester = SemesterPlan(2028, "Spring", 0.0, 16.0)
    semester.add_course(cs2)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs2.course_id
    assert "MCS-101" in issues[0].message


def test_previously_completed_prerequisite(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    cs2
):
    """Verify that historical courses satisfy prerequisites."""
    planning_student.complete_course(cs1.course_id)

    semester = SemesterPlan(2028, "Spring", 0.0, 16.0)
    semester.add_course(cs2)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid


def test_prerequisite_in_earlier_semester(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    cs2
):
    """Verify that earlier planned courses satisfy prerequisites."""
    fall = SemesterPlan(2027, "Fall", 0.0, 16.0)
    spring = SemesterPlan(2028, "Spring", 0.0, 16.0)

    fall.add_course(cs1)
    spring.add_course(cs2)

    # Insert out of order to verify chronological traversal.
    empty_academic_plan.add_semester(spring)
    empty_academic_plan.add_semester(fall)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert result.is_valid


def test_prerequisite_in_same_semester(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    cs2
):
    """Verify that same-semester prerequisites are insufficient."""
    semester = SemesterPlan(2028, "Spring", 0.0, 16.0)

    semester.add_course(cs1)
    semester.add_course(cs2)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    assert len(issues) == 1
    assert issues[0].course_id == cs2.course_id


def test_prerequisite_in_future_semester(
    validator,
    empty_academic_plan,
    planning_student,
    cs1,
    cs2
):
    """Verify that future courses cannot satisfy prerequisites."""
    spring = SemesterPlan(2028, "Spring", 0.0, 16.0)
    fall = SemesterPlan(2028, "Fall", 0.0, 16.0)

    spring.add_course(cs2)
    fall.add_course(cs1)

    empty_academic_plan.add_semester(spring)
    empty_academic_plan.add_semester(fall)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert len(result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )) == 1


def test_multiple_missing_prerequisites(
    validator,
    empty_academic_plan,
    planning_student,
    cs3
):
    """Verify that all missing prerequisite IDs are reported."""
    semester = SemesterPlan(2028, "Fall", 0.0, 16.0)
    semester.add_course(cs3)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    assert len(issues) == 1
    assert "MCS-102" in issues[0].message
    assert "MCS-201" in issues[0].message

def test_unsatisfied_degree_requirements(
    validator,
    empty_academic_plan,
    planning_student,
    degree_program
):
    """Verify that unmet degree requirements are reported."""
    result = validator.validate(
        empty_academic_plan,
        planning_student,
        [degree_program]
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.UNSATISFIED_REQUIREMENT
    )

    assert len(issues) == 3
    assert not result.is_valid

    assert all(
        issue.program_id == degree_program.program_id
        for issue in issues
    )


def test_satisfied_degree_requirements(
    validator,
    populated_academic_plan,
    planning_student,
    degree_program
):
    """Verify that planned courses satisfy degree requirements."""
    result = validator.validate(
        populated_academic_plan,
        planning_student,
        [degree_program]
    )

    assert not result.get_issues_by_type(
        ValidationIssueType.UNSATISFIED_REQUIREMENT
    )


def test_partially_satisfied_degree_requirements(
    validator,
    empty_academic_plan,
    planning_student,
    degree_program
):
    """Verify that only unsatisfied requirements are reported."""
    planning_student.completed_courses = {
        "MCS-101",
        "MCS-102"
    }

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        [degree_program]
    )

    issues = result.get_issues_by_type(
        ValidationIssueType.UNSATISFIED_REQUIREMENT
    )

    requirement_ids = {
        issue.requirement_id for issue in issues
    }

    assert len(issues) == 2
    assert requirement_ids == {"CS-CORE", "CS-ELECTIVES"}

def test_student_state_preserved(
    validator,
    populated_academic_plan,
    planning_student,
    degree_program
):
    """Verify that validation does not modify student history."""
    original_courses = planning_student.completed_courses.copy()

    validator.validate(
        populated_academic_plan,
        planning_student,
        [degree_program]
    )

    assert planning_student.completed_courses == original_courses


def test_plan_state_preserved(
    validator,
    populated_academic_plan,
    planning_student,
    degree_program
):
    """Verify that validation does not modify the academic plan."""
    original_courses = populated_academic_plan.get_all_course_ids()
    original_credits = populated_academic_plan.get_total_credits()
    original_count = populated_academic_plan.get_semester_count()

    validator.validate(
        populated_academic_plan,
        planning_student,
        [degree_program]
    )

    assert populated_academic_plan.get_all_course_ids() == original_courses
    assert populated_academic_plan.get_total_credits() == original_credits
    assert populated_academic_plan.get_semester_count() == original_count


def test_independent_validation_results(
    validator,
    empty_academic_plan,
    planning_student
):
    """Verify that each validation produces a fresh result."""
    planning_student.student_id = "S999"

    first_result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    planning_student.student_id = empty_academic_plan.student_id

    second_result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    assert first_result is not second_result
    assert not first_result.is_valid
    assert second_result.is_valid


def test_multiple_simultaneous_issues(
    validator,
    empty_academic_plan,
    planning_student,
    cs2
):
    """Verify that validation collects multiple issue categories."""
    planning_student.student_id = "S999"

    semester = SemesterPlan(2029, "Spring", 8.0, 16.0)
    semester.add_course(cs2)

    empty_academic_plan.add_semester(semester)

    result = validator.validate(
        empty_academic_plan,
        planning_student,
        []
    )

    issue_types = {
        issue.issue_type
        for issue in result.get_all_issues()
    }

    assert issue_types == {
        ValidationIssueType.STUDENT_MISMATCH,
        ValidationIssueType.GRADUATION_DEADLINE,
        ValidationIssueType.INVALID_CREDIT_LOAD,
        ValidationIssueType.MISSING_PREREQUISITE
    }

    assert result.get_issue_count() == 4