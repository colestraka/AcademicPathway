"""Test persistent storage and retrieval of academic plans."""

import sqlite3

import pytest

from database.connection import DatabaseManager
from models.academic_plan import AcademicPlan
from models.semester_plan import SemesterPlan
from repositories.academic_plan_repository import (
    AcademicPlanRepository
)
from repositories.course_repository import CourseRepository
from repositories.student_repository import StudentRepository
from copy import deepcopy

@pytest.fixture
def plan_repository(tmp_path, requirement_catalog, planning_student):
    """Create an isolated database with courses and a student."""
    database = DatabaseManager(tmp_path / "test.db")
    database.initialize_database()

    course_repository = CourseRepository(database)
    course_repository.add_courses(
        requirement_catalog.get_all_courses()
    )

    student_repository = StudentRepository(database)
    student_repository.add_student(planning_student)

    return AcademicPlanRepository(database)


@pytest.fixture
def stored_plan(planning_student, cs1, cs2):
    """Create a sample academic plan with two semesters."""
    plan = AcademicPlan(
        plan_id="TEST-PLAN",
        student_id=planning_student.student_id
    )

    fall = SemesterPlan(
        year=2027,
        semester="Fall",
        min_credits=0,
        max_credits=18
    )

    spring = SemesterPlan(
        year=2028,
        semester="Spring",
        min_credits=0,
        max_credits=18
    )

    fall.add_course(cs1)
    spring.add_course(cs2)

    plan.add_semester(fall)
    plan.add_semester(spring)

    return plan


def test_add_and_get_plan(plan_repository, stored_plan):
    """Verify an academic plan survives database storage."""
    plan_repository.add_plan(stored_plan)

    retrieved = plan_repository.get_plan(stored_plan.plan_id)

    assert retrieved is not None
    assert retrieved.plan_id == stored_plan.plan_id
    assert retrieved.student_id == stored_plan.student_id
    assert retrieved.get_semester_count() == 2
    assert retrieved.get_total_credits() == 8.0

    assert retrieved.get_all_course_ids() == {
        "MCS-101",
        "MCS-102"
    }

    semesters = retrieved.get_all_semesters()

    assert semesters[0].year == 2027
    assert semesters[0].semester == "Fall"
    assert semesters[0].contains_course("MCS-101")
    assert semesters[0].min_credits == 0
    assert semesters[0].max_credits == 18

    assert semesters[1].year == 2028
    assert semesters[1].semester == "Spring"
    assert semesters[1].contains_course("MCS-102")


def test_get_missing_plan(plan_repository):
    """Verify missing plans return None."""
    assert plan_repository.get_plan("UNKNOWN") is None


def test_add_duplicate_plan(plan_repository, stored_plan):
    """Verify duplicate plan identifiers are rejected."""
    plan_repository.add_plan(stored_plan)

    with pytest.raises(sqlite3.IntegrityError):
        plan_repository.add_plan(stored_plan)


def test_preserve_empty_semester(plan_repository, stored_plan):
    """Verify empty semesters survive database storage."""
    empty_semester = SemesterPlan(
        year=2027,
        semester="Spring",
        min_credits=0,
        max_credits=18
    )

    stored_plan.add_semester(empty_semester)
    plan_repository.add_plan(stored_plan)

    retrieved = plan_repository.get_plan(stored_plan.plan_id)

    assert retrieved is not None
    assert retrieved.get_semester_count() == 3

    first_semester = retrieved.get_first_semester()

    assert first_semester is not None
    assert first_semester.semester == "Spring"
    assert first_semester.year == 2027
    assert first_semester.get_course_count() == 0


def test_failed_plan_insert_rolls_back(
    plan_repository,
    stored_plan,
    cs1
):
    """Verify unknown courses prevent partial plan storage."""
    unknown_course = deepcopy(cs1)
    unknown_course.course_id = "UNKNOWN"

    semester = SemesterPlan(
        year=2028,
        semester="Fall",
        min_credits=0,
        max_credits=18
    )

    semester.add_course(unknown_course)
    stored_plan.add_semester(semester)

    with pytest.raises(sqlite3.IntegrityError):
        plan_repository.add_plan(stored_plan)

    assert plan_repository.get_plan(stored_plan.plan_id) is None

def test_get_plans_by_student(
    plan_repository,
    stored_plan,
    planning_student
):
    """Verify only plans belonging to a student are returned."""
    second_plan = deepcopy(stored_plan)
    second_plan.plan_id = "SECOND-PLAN"

    other_student = deepcopy(planning_student)
    other_student.student_id = "OTHER-STUDENT"

    student_repository = StudentRepository(
        plan_repository.database
    )
    student_repository.add_student(other_student)

    other_plan = AcademicPlan(
        plan_id="OTHER-PLAN",
        student_id=other_student.student_id
    )

    plan_repository.add_plan(stored_plan)
    plan_repository.add_plan(second_plan)
    plan_repository.add_plan(other_plan)

    plans = plan_repository.get_plans_by_student(
        stored_plan.student_id
    )

    assert len(plans) == 2

    assert {plan.plan_id for plan in plans} == {
        stored_plan.plan_id,
        second_plan.plan_id
    }


def test_get_plans_by_student_empty(plan_repository):
    """Verify students without saved plans return an empty list."""
    assert plan_repository.get_plans_by_student("UNKNOWN") == []


def test_update_plan(plan_repository, stored_plan, discrete_math):
    """Verify changes to scheduled courses are persisted."""
    plan_repository.add_plan(stored_plan)

    semester = stored_plan.get_semester(2027, "Fall")
    semester.add_course(discrete_math)

    assert plan_repository.update_plan(stored_plan)

    retrieved = plan_repository.get_plan(stored_plan.plan_id)

    assert retrieved is not None
    assert retrieved.get_total_credits() == 12.0
    assert retrieved.contains_course(discrete_math.course_id)


def test_update_missing_plan(plan_repository, stored_plan):
    """Verify updating a missing plan returns False."""
    assert not plan_repository.update_plan(stored_plan)


def test_update_plan_rejects_ownership_change(
    plan_repository,
    stored_plan
):
    """Verify an existing plan cannot change student ownership."""
    plan_repository.add_plan(stored_plan)

    original_student_id = stored_plan.student_id
    stored_plan.student_id = "OTHER-STUDENT"

    with pytest.raises(ValueError):
        plan_repository.update_plan(stored_plan)

    retrieved = plan_repository.get_plan(stored_plan.plan_id)

    assert retrieved is not None
    assert retrieved.student_id == original_student_id


def test_failed_plan_update_rolls_back(
    plan_repository,
    stored_plan,
    cs1
):
    """Verify failed updates preserve the original plan."""
    plan_repository.add_plan(stored_plan)

    unknown_course = deepcopy(cs1)
    unknown_course.course_id = "UNKNOWN"

    semester = stored_plan.get_semester(2027, "Fall")
    semester.add_course(unknown_course)

    with pytest.raises(sqlite3.IntegrityError):
        plan_repository.update_plan(stored_plan)

    retrieved = plan_repository.get_plan(stored_plan.plan_id)

    assert retrieved is not None
    assert retrieved.get_total_credits() == 8.0

    assert retrieved.get_all_course_ids() == {
        "MCS-101",
        "MCS-102"
    }


def test_remove_plan(plan_repository, stored_plan):
    """Verify plan deletion preserves students and courses."""
    plan_repository.add_plan(stored_plan)

    assert plan_repository.remove_plan(stored_plan.plan_id)
    assert plan_repository.get_plan(stored_plan.plan_id) is None
    assert not plan_repository.remove_plan(stored_plan.plan_id)

    with plan_repository.database.get_connection() as connection:
        for table in (
            "semester_plans",
            "semester_plan_courses"
        ):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0

        student_count = connection.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        course_count = connection.execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0]

        assert student_count == 1
        assert course_count == 4