"""Test integration between academic planning and persistence."""

import pytest

from database.connection import DatabaseManager
from services.academic_planning_service import (
    AcademicPlanningService
)


@pytest.fixture
def planning_service(
    tmp_path,
    requirement_catalog,
    planning_student,
    full_cs_program
):
    """Create a service backed by an isolated database."""
    database = DatabaseManager(tmp_path / "test.db")
    database.initialize_database()

    service = AcademicPlanningService(database)

    service.course_repository.add_courses(
        requirement_catalog.get_all_courses()
    )

    # Allow the small test catalog to produce valid schedules.
    planning_student.min_credits_per_semester = 0
    planning_student.max_credits_per_semester = 16

    service.student_repository.add_student(planning_student)
    service.program_repository.add_program(full_cs_program)

    return service


def test_load_catalog(planning_service):
    """Verify stored courses are reconstructed into a catalog."""
    catalog = planning_service.load_catalog()

    assert len(catalog.get_all_courses()) == 4
    assert catalog.contains_course("MCS-101")
    assert catalog.contains_course("MCS-301")


def test_generate_and_save_plan(
    planning_service,
    planning_student,
    full_cs_program
):
    """Verify generated plans can be saved and retrieved."""
    result = planning_service.generate_plan(
        plan_id="GREEDY-TEST",
        student_id=planning_student.student_id,
        program_ids=[full_cs_program.program_id],
        start_year=2027,
        start_semester="Fall",
        save=True
    )

    assert result.is_successful

    saved_plan = planning_service.plan_repository.get_plan(
        "GREEDY-TEST"
    )

    assert saved_plan is not None
    assert saved_plan.get_all_course_ids() == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }


def test_generate_without_saving(
    planning_service,
    planning_student,
    full_cs_program
):
    """Verify generation does not require persistent storage."""
    result = planning_service.generate_plan(
        plan_id="UNSAVED",
        student_id=planning_student.student_id,
        program_ids=[full_cs_program.program_id],
        start_year=2027,
        start_semester="Fall"
    )

    assert result.is_successful

    assert planning_service.plan_repository.get_plan(
        "UNSAVED"
    ) is None


def test_optimize_and_save_plan(
    planning_service,
    planning_student,
    full_cs_program
):
    """Verify optimized plans can be persisted."""
    result = planning_service.optimize_plan(
        plan_id="OPTIMIZED-TEST",
        student_id=planning_student.student_id,
        program_ids=[full_cs_program.program_id],
        start_year=2027,
        start_semester="Fall",
        max_states=10_000,
        save=True
    )

    assert result.is_successful
    assert result.is_optimal

    saved_plan = planning_service.plan_repository.get_plan(
        "OPTIMIZED-TEST"
    )

    assert saved_plan is not None
    assert saved_plan.get_total_credits() == 16.0


def test_validate_saved_plan(
    planning_service,
    planning_student,
    full_cs_program
):
    """Verify persisted plans remain academically valid."""
    planning_service.generate_plan(
        plan_id="VALIDATION-TEST",
        student_id=planning_student.student_id,
        program_ids=[full_cs_program.program_id],
        start_year=2027,
        start_semester="Fall",
        save=True
    )

    result = planning_service.validate_plan(
        plan_id="VALIDATION-TEST",
        program_ids=[full_cs_program.program_id]
    )

    assert result.is_valid


def test_generate_missing_student(
    planning_service,
    full_cs_program
):
    """Verify unknown students are rejected."""
    with pytest.raises(ValueError, match="Student not found"):
        planning_service.generate_plan(
            plan_id="INVALID",
            student_id="UNKNOWN",
            program_ids=[full_cs_program.program_id],
            start_year=2027,
            start_semester="Fall"
        )


def test_generate_missing_program(
    planning_service,
    planning_student
):
    """Verify unknown degree programs are rejected."""
    with pytest.raises(ValueError, match="Degree program not found"):
        planning_service.generate_plan(
            plan_id="INVALID",
            student_id=planning_student.student_id,
            program_ids=["UNKNOWN"],
            start_year=2027,
            start_semester="Fall"
        )