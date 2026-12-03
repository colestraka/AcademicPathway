"""Unit tests for the SemesterPlan class."""

import pytest

from models.semester_plan import SemesterPlan


def test_semester_creation(empty_semester):
    """Verify that a semester is initialized correctly."""
    assert empty_semester.year == 2027
    assert empty_semester.semester == "Fall"
    assert empty_semester.min_credits == 8.0
    assert empty_semester.max_credits == 16.0
    assert empty_semester.get_course_count() == 0


@pytest.mark.parametrize("year", [0, -1])
def test_invalid_year(year):
    """Verify that nonpositive years are rejected."""
    with pytest.raises(ValueError):
        SemesterPlan(year, "Fall", 8.0, 16.0)


@pytest.mark.parametrize("semester", ["Summer", "Winter", "", "Invalid"])
def test_invalid_semester(semester):
    """Verify that unsupported semesters are rejected."""
    with pytest.raises(ValueError):
        SemesterPlan(2027, semester, 8.0, 16.0)


@pytest.mark.parametrize(
    "semester, expected",
    [
        ("fall", "Fall"),
        ("FALL", "Fall"),
        (" spring ", "Spring"),
        ("SPRING", "Spring")
    ]
)
def test_semester_normalization(semester, expected):
    """Verify that semester names are normalized."""
    plan = SemesterPlan(2027, semester, 8.0, 16.0)

    assert plan.semester == expected


@pytest.mark.parametrize(
    "min_credits, max_credits",
    [
        (-1.0, 16.0),
        (8.0, 0.0),
        (8.0, -1.0),
        (20.0, 16.0),
        (float("inf"), 16.0),
        (8.0, float("inf")),
        (float("nan"), 16.0),
        (8.0, float("nan"))
    ]
)
def test_invalid_credit_limits(min_credits, max_credits):
    """Verify that invalid credit limits are rejected."""
    with pytest.raises(ValueError):
        SemesterPlan(
            2027,
            "Fall",
            min_credits,
            max_credits
        )


def test_equal_credit_limits():
    """Verify that equal credit limits are allowed."""
    plan = SemesterPlan(2027, "Fall", 16.0, 16.0)

    assert plan.min_credits == plan.max_credits


def test_zero_minimum_credits():
    """Verify that a zero-credit minimum is allowed."""
    plan = SemesterPlan(2027, "Fall", 0.0, 16.0)

    assert plan.min_credits == 0.0
    assert plan.is_valid_credit_load()

def test_add_course(empty_semester, cs1):
    """Verify that a valid course can be scheduled."""
    empty_semester.add_course(cs1)

    assert empty_semester.contains_course(cs1.course_id)
    assert empty_semester.get_course_count() == 1


def test_add_multiple_courses(empty_semester, cs1, discrete_math):
    """Verify that multiple courses can be scheduled."""
    empty_semester.add_course(cs1)
    empty_semester.add_course(discrete_math)

    assert empty_semester.get_course_count() == 2


def test_add_duplicate_course(empty_semester, cs1):
    """Verify that duplicate courses are rejected."""
    empty_semester.add_course(cs1)

    with pytest.raises(ValueError):
        empty_semester.add_course(cs1)

    assert empty_semester.get_course_count() == 1


def test_add_unavailable_course(empty_semester, cs2):
    """Verify that courses unavailable in the semester are rejected."""
    with pytest.raises(ValueError):
        empty_semester.add_course(cs2)

    assert empty_semester.get_course_count() == 0


def test_add_course_exceeding_capacity(cs1, discrete_math):
    """Verify that courses exceeding credit limits are rejected."""
    plan = SemesterPlan(2027, "Fall", 0.0, 4.0)
    plan.add_course(cs1)

    with pytest.raises(ValueError):
        plan.add_course(discrete_math)

    assert plan.get_total_credits() == 4.0


def test_add_invalid_course_type(empty_semester):
    """Verify that non-Course objects are rejected."""
    with pytest.raises(TypeError):
        empty_semester.add_course("MCS-101")


def test_add_course_at_exact_capacity(cs1):
    """Verify that reaching the maximum credit limit is allowed."""
    plan = SemesterPlan(2027, "Fall", 0.0, 4.0)
    plan.add_course(cs1)

    assert plan.get_remaining_capacity() == 0.0
    assert plan.is_valid_credit_load()

def test_contains_scheduled_course(populated_semester, cs1):
    """Verify that scheduled courses can be identified."""
    assert populated_semester.contains_course(cs1.course_id)


def test_contains_missing_course(empty_semester):
    """Verify that missing courses are not identified as scheduled."""
    assert not empty_semester.contains_course("MCS-999")


def test_get_course(populated_semester, cs1):
    """Verify that a scheduled course can be retrieved."""
    assert populated_semester.get_course(cs1.course_id) is cs1


def test_get_missing_course(empty_semester):
    """Verify that retrieving a missing course returns None."""
    assert empty_semester.get_course("MCS-999") is None


def test_get_all_courses(populated_semester, cs1, discrete_math):
    """Verify that all scheduled courses can be retrieved."""
    courses = populated_semester.get_all_courses()

    assert len(courses) == 2
    assert cs1 in courses
    assert discrete_math in courses


def test_get_all_courses_empty(empty_semester):
    """Verify that an empty semester returns an empty list."""
    assert empty_semester.get_all_courses() == []


def test_get_all_courses_independence(populated_semester):
    """Verify that modifying the returned list does not alter the plan."""
    courses = populated_semester.get_all_courses()
    courses.clear()

    assert populated_semester.get_course_count() == 2

def test_remove_course(populated_semester, cs1):
    """Verify that a scheduled course can be removed."""
    assert populated_semester.remove_course(cs1.course_id)
    assert not populated_semester.contains_course(cs1.course_id)
    assert populated_semester.get_course_count() == 1


def test_remove_missing_course(empty_semester):
    """Verify that removing a missing course returns False."""
    assert not empty_semester.remove_course("MCS-999")


def test_remove_all_courses(populated_semester, cs1, discrete_math):
    """Verify that all scheduled courses can be removed."""
    populated_semester.remove_course(cs1.course_id)
    populated_semester.remove_course(discrete_math.course_id)

    assert populated_semester.get_course_count() == 0
    assert populated_semester.get_total_credits() == 0.0


def test_remove_course_below_minimum(populated_semester, cs1):
    """Verify that removal below the minimum credit load is allowed."""
    assert populated_semester.is_valid_credit_load()

    assert populated_semester.remove_course(cs1.course_id)

    assert not populated_semester.meets_minimum_credits()
    assert not populated_semester.is_valid_credit_load()

def test_empty_semester_credits(empty_semester):
    """Verify that an empty semester contains zero credits."""
    assert empty_semester.get_total_credits() == 0.0


def test_total_credits(populated_semester):
    """Verify that scheduled course credits are summed correctly."""
    assert populated_semester.get_total_credits() == 8.0


def test_credits_after_addition(populated_semester, cs3):
    """Verify that credits update after adding a course."""
    populated_semester.add_course(cs3)

    assert populated_semester.get_total_credits() == 12.0


def test_credits_after_removal(populated_semester, cs1):
    """Verify that credits update after removing a course."""
    populated_semester.remove_course(cs1.course_id)

    assert populated_semester.get_total_credits() == 4.0


def test_empty_semester_capacity(empty_semester):
    """Verify that an empty semester has full credit capacity."""
    assert empty_semester.get_remaining_capacity() == 16.0


def test_remaining_capacity(populated_semester):
    """Verify that scheduled credits reduce remaining capacity."""
    assert populated_semester.get_remaining_capacity() == 8.0


def test_capacity_after_removal(populated_semester, cs1):
    """Verify that removing a course restores credit capacity."""
    populated_semester.remove_course(cs1.course_id)

    assert populated_semester.get_remaining_capacity() == 12.0

def test_below_minimum_credits(empty_semester, cs1):
    """Verify that insufficient credits fail minimum validation."""
    empty_semester.add_course(cs1)

    assert not empty_semester.meets_minimum_credits()


def test_exact_minimum_credits(populated_semester):
    """Verify that meeting the exact minimum is sufficient."""
    assert populated_semester.meets_minimum_credits()


def test_above_minimum_credits(populated_semester, cs3):
    """Verify that exceeding the minimum is allowed."""
    populated_semester.add_course(cs3)

    assert populated_semester.meets_minimum_credits()


def test_invalid_empty_credit_load(empty_semester):
    """Verify that an empty semester fails a positive minimum."""
    assert not empty_semester.is_valid_credit_load()


def test_valid_credit_load(populated_semester):
    """Verify that credits within both limits are valid."""
    assert populated_semester.is_valid_credit_load()


def test_credit_load_above_maximum(cs1):
    """Verify that validation detects credits above the maximum."""
    plan = SemesterPlan(2027, "Fall", 0.0, 8.0)
    plan.add_course(cs1)

    # Simulate a reduction in the student's credit limit.
    plan.max_credits = 2.0

    assert plan.meets_minimum_credits()
    assert not plan.is_valid_credit_load()

def test_can_add_valid_course(empty_semester, cs1):
    """Verify that an eligible course can be scheduled."""
    assert empty_semester.can_add_course(cs1)


def test_cannot_add_duplicate_course(populated_semester, cs1):
    """Verify that duplicate courses are ineligible."""
    assert not populated_semester.can_add_course(cs1)


def test_cannot_add_unavailable_course(empty_semester, cs2):
    """Verify that unavailable courses are ineligible."""
    assert not empty_semester.can_add_course(cs2)


def test_cannot_add_course_over_capacity(cs1, discrete_math):
    """Verify that courses exceeding capacity are ineligible."""
    plan = SemesterPlan(2027, "Fall", 0.0, 4.0)
    plan.add_course(cs1)

    assert not plan.can_add_course(discrete_math)


def test_can_add_course_at_exact_capacity(cs1):
    """Verify that a course fitting exactly is eligible."""
    plan = SemesterPlan(2027, "Fall", 0.0, 4.0)

    assert plan.can_add_course(cs1)


def test_can_add_course_without_modification(empty_semester, cs1):
    """Verify that checking eligibility does not modify the plan."""
    assert empty_semester.can_add_course(cs1)

    assert empty_semester.get_course_count() == 0
    assert empty_semester.get_total_credits() == 0.0


def test_spring_course_availability(cs2):
    """Verify that a spring-only course is eligible in spring."""
    plan = SemesterPlan(2027, "Spring", 0.0, 16.0)

    assert plan.can_add_course(cs2)