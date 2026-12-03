"""Unit tests for the AcademicPlan class."""

import pytest

from models.academic_plan import AcademicPlan
from models.semester_plan import SemesterPlan


def test_academic_plan_creation(empty_academic_plan):
    """Verify that an academic plan initializes correctly."""
    assert empty_academic_plan.plan_id == "PLAN-001"
    assert empty_academic_plan.student_id == "S001"
    assert empty_academic_plan.get_semester_count() == 0


@pytest.mark.parametrize("plan_id", ["", "   "])
def test_invalid_plan_id(plan_id):
    """Verify that empty plan identifiers are rejected."""
    with pytest.raises(ValueError):
        AcademicPlan(plan_id, "S001")


@pytest.mark.parametrize("student_id", ["", "   "])
def test_invalid_student_id(student_id):
    """Verify that empty student identifiers are rejected."""
    with pytest.raises(ValueError):
        AcademicPlan("PLAN-001", student_id)


def test_identifier_normalization():
    """Verify that surrounding whitespace is removed."""
    plan = AcademicPlan(" PLAN-001 ", " S001 ")

    assert plan.plan_id == "PLAN-001"
    assert plan.student_id == "S001"

def test_add_semester(empty_academic_plan, fall_2027):
    """Verify that a semester can be added."""
    empty_academic_plan.add_semester(fall_2027)

    assert empty_academic_plan.contains_semester(2027, "Fall")
    assert empty_academic_plan.get_semester_count() == 1


def test_add_multiple_semesters(populated_academic_plan):
    """Verify that multiple semesters can be added."""
    assert populated_academic_plan.get_semester_count() == 3


def test_add_duplicate_semester(empty_academic_plan, fall_2027):
    """Verify that duplicate semester keys are rejected."""
    empty_academic_plan.add_semester(fall_2027)

    duplicate = SemesterPlan(2027, "Fall", 0.0, 16.0)

    with pytest.raises(ValueError):
        empty_academic_plan.add_semester(duplicate)

    assert empty_academic_plan.get_semester_count() == 1
    assert empty_academic_plan.get_semester(2027, "Fall") is fall_2027


def test_add_invalid_semester_type(empty_academic_plan):
    """Verify that invalid semester objects are rejected."""
    with pytest.raises(TypeError):
        empty_academic_plan.add_semester("Fall 2027")


def test_add_same_year_different_semesters(empty_academic_plan):
    """Verify that different semesters in one year are allowed."""
    spring = SemesterPlan(2027, "Spring", 0.0, 16.0)
    fall = SemesterPlan(2027, "Fall", 0.0, 16.0)

    empty_academic_plan.add_semester(spring)
    empty_academic_plan.add_semester(fall)

    assert empty_academic_plan.get_semester_count() == 2


def test_add_same_semester_different_years(empty_academic_plan):
    """Verify that identical terms in different years are allowed."""
    first = SemesterPlan(2027, "Fall", 0.0, 16.0)
    second = SemesterPlan(2028, "Fall", 0.0, 16.0)

    empty_academic_plan.add_semester(first)
    empty_academic_plan.add_semester(second)

    assert empty_academic_plan.get_semester_count() == 2

def test_contains_existing_semester(populated_academic_plan):
    """Verify that an existing semester can be located."""
    assert populated_academic_plan.contains_semester(2027, "Fall")


def test_contains_missing_semester(populated_academic_plan):
    """Verify that a missing semester returns False."""
    assert not populated_academic_plan.contains_semester(2030, "Fall")


def test_get_semester(populated_academic_plan, fall_2027):
    """Verify that the correct semester object is returned."""
    assert populated_academic_plan.get_semester(2027, "Fall") is fall_2027


def test_get_missing_semester(populated_academic_plan):
    """Verify that retrieving a missing semester returns None."""
    assert populated_academic_plan.get_semester(2030, "Fall") is None


@pytest.mark.parametrize("semester", ["fall", "FALL", " Fall "])
def test_semester_lookup_normalization(
    populated_academic_plan, fall_2027, semester
):
    """Verify that semester lookups normalize input."""
    assert populated_academic_plan.contains_semester(2027, semester)
    assert populated_academic_plan.get_semester(2027, semester) is fall_2027


def test_get_all_semesters_empty(empty_academic_plan):
    """Verify that an empty academic plan returns an empty list."""
    assert empty_academic_plan.get_all_semesters() == []


def test_get_all_semesters_independence(populated_academic_plan):
    """Verify that modifying the returned list does not remove semesters."""
    semesters = populated_academic_plan.get_all_semesters()
    semesters.clear()

    assert populated_academic_plan.get_semester_count() == 3

def test_remove_semester(populated_academic_plan):
    """Verify that an existing semester can be removed."""
    assert populated_academic_plan.remove_semester(2027, "Fall")
    assert not populated_academic_plan.contains_semester(2027, "Fall")
    assert populated_academic_plan.get_semester_count() == 2


def test_remove_missing_semester(populated_academic_plan):
    """Verify that removing a missing semester returns False."""
    assert not populated_academic_plan.remove_semester(2030, "Fall")
    assert populated_academic_plan.get_semester_count() == 3


def test_remove_semester_normalization(populated_academic_plan):
    """Verify that removal normalizes the semester name."""
    assert populated_academic_plan.remove_semester(2027, " FALL ")
    assert not populated_academic_plan.contains_semester(2027, "Fall")


def test_remove_all_semesters(populated_academic_plan):
    """Verify that all semesters can be removed."""
    populated_academic_plan.remove_semester(2027, "Fall")
    populated_academic_plan.remove_semester(2028, "Spring")
    populated_academic_plan.remove_semester(2028, "Fall")

    assert populated_academic_plan.get_semester_count() == 0
    assert populated_academic_plan.get_all_semesters() == []


def test_remove_semester_updates_credits(populated_academic_plan):
    """Verify that removing a semester updates total planned credits."""
    populated_academic_plan.remove_semester(2027, "Fall")

    assert populated_academic_plan.get_total_credits() == 8.0

def test_chronological_sorting(
    populated_academic_plan,
    fall_2027,
    spring_2028,
    fall_2028
):
    """Verify that semesters are returned chronologically."""
    assert populated_academic_plan.get_all_semesters() == [
        fall_2027,
        spring_2028,
        fall_2028
    ]


def test_sorting_within_same_year(empty_academic_plan):
    """Verify that Spring precedes Fall within the same year."""
    fall = SemesterPlan(2027, "Fall", 0.0, 16.0)
    spring = SemesterPlan(2027, "Spring", 0.0, 16.0)

    empty_academic_plan.add_semester(fall)
    empty_academic_plan.add_semester(spring)

    assert empty_academic_plan.get_all_semesters() == [
        spring,
        fall
    ]


def test_get_first_semester(populated_academic_plan, fall_2027):
    """Verify that the earliest semester is returned."""
    assert populated_academic_plan.get_first_semester() is fall_2027


def test_get_last_semester(populated_academic_plan, fall_2028):
    """Verify that the latest semester is returned."""
    assert populated_academic_plan.get_last_semester() is fall_2028


def test_get_first_semester_empty(empty_academic_plan):
    """Verify that an empty plan has no earliest semester."""
    assert empty_academic_plan.get_first_semester() is None


def test_get_last_semester_empty(empty_academic_plan):
    """Verify that an empty plan has no latest semester."""
    assert empty_academic_plan.get_last_semester() is None


def test_single_semester_boundaries(empty_academic_plan, fall_2027):
    """Verify that a single semester is both earliest and latest."""
    empty_academic_plan.add_semester(fall_2027)

    assert empty_academic_plan.get_first_semester() is fall_2027
    assert empty_academic_plan.get_last_semester() is fall_2027

def test_empty_plan_credits(empty_academic_plan):
    """Verify that an empty academic plan contains zero credits."""
    assert empty_academic_plan.get_total_credits() == 0.0


def test_total_planned_credits(populated_academic_plan):
    """Verify that credits are summed across all semesters."""
    assert populated_academic_plan.get_total_credits() == 16.0


def test_credits_after_adding_semester(
    empty_academic_plan, fall_2027
):
    """Verify that adding a semester increases planned credits."""
    empty_academic_plan.add_semester(fall_2027)

    assert empty_academic_plan.get_total_credits() == 8.0


def test_credits_after_course_removal(
    populated_academic_plan, fall_2027, cs1
):
    """Verify that removing a course updates planned credits."""
    fall_2027.remove_course(cs1.course_id)

    assert populated_academic_plan.get_total_credits() == 12.0


def test_credits_after_course_addition(
    populated_academic_plan, fall_2028, cs1
):
    """Verify that adding a course updates planned credits."""
    fall_2028.add_course(cs1)

    assert populated_academic_plan.get_total_credits() == 20.0

def test_get_all_course_ids(populated_academic_plan):
    """Verify that all scheduled course IDs are retrieved."""
    assert populated_academic_plan.get_all_course_ids() == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }


def test_get_all_course_ids_empty(empty_academic_plan):
    """Verify that an empty plan returns an empty set."""
    assert empty_academic_plan.get_all_course_ids() == set()


def test_get_unique_course_ids(
    populated_academic_plan, fall_2028, cs1
):
    """Verify that duplicate course IDs appear only once."""
    fall_2028.add_course(cs1)

    assert len(populated_academic_plan.get_all_course_ids()) == 4


def test_course_ids_independence(populated_academic_plan):
    """Verify that modifying the returned set does not alter the plan."""
    course_ids = populated_academic_plan.get_all_course_ids()
    course_ids.clear()

    assert len(populated_academic_plan.get_all_course_ids()) == 4


@pytest.mark.parametrize(
    "course_id",
    ["MCS-101", "MCS-102", "MCS-201", "MCS-301"]
)
def test_contains_scheduled_course(
    populated_academic_plan, course_id
):
    """Verify that scheduled courses can be located."""
    assert populated_academic_plan.contains_course(course_id)


def test_contains_missing_course(populated_academic_plan):
    """Verify that an unscheduled course returns False."""
    assert not populated_academic_plan.contains_course("MCS-999")


def test_contains_course_empty(empty_academic_plan):
    """Verify that an empty plan contains no courses."""
    assert not empty_academic_plan.contains_course("MCS-101")


def test_get_course_semester(
    populated_academic_plan, spring_2028
):
    """Verify that the correct course semester is returned."""
    assert (
        populated_academic_plan.get_course_semester("MCS-102")
        is spring_2028
    )


def test_get_missing_course_semester(populated_academic_plan):
    """Verify that an unscheduled course returns None."""
    assert (
        populated_academic_plan.get_course_semester("MCS-999")
        is None
    )


def test_get_earliest_course_semester(
    populated_academic_plan, fall_2027, fall_2028, cs1
):
    """Verify that the earliest occurrence of a course is returned."""
    fall_2028.add_course(cs1)

    assert (
        populated_academic_plan.get_course_semester("MCS-101")
        is fall_2027
    )

@pytest.mark.parametrize(
    "year, semester, expected",
    [
        (2027, "Spring", set()),
        (2027, "Fall", set()),
        (2028, "Spring", {"MCS-101", "MCS-201"}),
        (2028, "Fall", {"MCS-101", "MCS-201", "MCS-102"}),
        (
            2029,
            "Spring",
            {"MCS-101", "MCS-201", "MCS-102", "MCS-301"}
        )
    ]
)
def test_courses_before_semester(
    populated_academic_plan, year, semester, expected
):
    """Verify that only courses from earlier semesters are returned."""
    assert (
        populated_academic_plan.get_courses_before_semester(
            year, semester
        ) == expected
    )


def test_courses_before_semester_empty(empty_academic_plan):
    """Verify that an empty plan returns no earlier courses."""
    assert (
        empty_academic_plan.get_courses_before_semester(
            2028, "Fall"
        ) == set()
    )


def test_courses_before_semester_normalization(
    populated_academic_plan
):
    """Verify that semester names are normalized."""
    assert (
        populated_academic_plan.get_courses_before_semester(
            2028, " FALL "
        ) == {"MCS-101", "MCS-201", "MCS-102"}
    )


@pytest.mark.parametrize("year", [0, -1])
def test_courses_before_invalid_year(empty_academic_plan, year):
    """Verify that invalid calendar years are rejected."""
    with pytest.raises(ValueError):
        empty_academic_plan.get_courses_before_semester(
            year, "Fall"
        )


@pytest.mark.parametrize("semester", ["Summer", "Winter", ""])
def test_courses_before_invalid_semester(
    empty_academic_plan, semester
):
    """Verify that invalid semester names are rejected."""
    with pytest.raises(ValueError):
        empty_academic_plan.get_courses_before_semester(
            2028, semester
        )


def test_courses_before_semester_unique(
    populated_academic_plan, fall_2028, cs1
):
    """Verify that earlier course IDs remain unique."""
    fall_2028.add_course(cs1)

    assert (
        populated_academic_plan.get_courses_before_semester(
            2029, "Spring"
        ) == {"MCS-101", "MCS-102", "MCS-201", "MCS-301"}
    )