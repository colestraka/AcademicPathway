"""Shared Pytest fixtures for academic planning tests.

Provides reusable sample courses and other academic objects
for consistent testing across multiple test modules.
"""

import pytest

from models.course import Course
from models.student import Student

from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)
from models.course_catalog import CourseCatalog

from models.degree_program import DegreeProgram, ProgramType

from models.semester_plan import SemesterPlan

from models.academic_plan import AcademicPlan

from algorithms.plan_validator import PlanValidator

from models.validation_result import (
    ValidationIssueType,
    ValidationIssue,
    ValidationResult
)

from algorithms.plan_generator import PlanGenerator

from fastapi.testclient import TestClient

from api.app import app
from api.dependencies import get_planning_service
from database.connection import DatabaseManager
from services.academic_planning_service import AcademicPlanningService

@pytest.fixture
def cs1():
    """Create a sample course with no prerequisites."""
    return Course(
        course_id="MCS-101",
        name="Computer Science I",
        credits=4.0,
        prerequisites=[],
        requirements=["Computer Science"],
        offered_semesters=["Fall", "Spring"]
    )

@pytest.fixture
def cs2():
    """Create a sample course with no prerequisites."""
    return Course(
        course_id="MCS-102",
        name="Computer Science II",
        credits=4.0,
        prerequisites=["MCS-101"],
        requirements=["Computer Science"],
        offered_semesters=["Spring"]
    )

@pytest.fixture
def cs3():
    """Create a sample course with no prerequisites."""
    return Course(
        course_id="MCS-301",
        name="Algorithms",
        credits=4.0,
        prerequisites=["MCS-102", "MCS-201"],
        requirements=["Computer Science"],
        offered_semesters=["Fall"]
    )

@pytest.fixture
def discrete_math():
    """Provide a Discrete Mathematics course for testing."""
    return Course(
        course_id="MCS-201",
        name="Discrete Mathematics",
        credits=4.0,
        prerequisites=[],
        requirements=["Computer Science"],
        offered_semesters=["Fall", "Spring"]
    )

@pytest.fixture
def student_data():
    """Provide valid student data for testing."""
    return {
        "student_id": "S001",
        "name": "Test Student",
        "majors": ["Computer Science", "Music"],
        "minors": ["Religion"],
        "completed_courses": {"MCS-101", "MCS-102"},
        "graduation_year": 2028,
        "graduation_semester": "Fall",
        "min_credits_per_semester": 12.0,
        "max_credits_per_semester": 18.0
    }


@pytest.fixture
def student(student_data):
    """Provide a valid Student object for testing."""
    return Student(**student_data)


@pytest.fixture
def requirement_catalog(cs1, cs2, cs3, discrete_math):
    """Provide a course catalog for degree requirement testing."""
    catalog = CourseCatalog()

    for course in [cs1, cs2, cs3, discrete_math]:
        catalog.add_course(course)

    return catalog


@pytest.fixture
def required_requirement():
    """Provide a required course requirement for testing."""
    return RequiredCourseRequirement(
        requirement_id="CS-CORE",
        name="Computer Science Core",
        required_courses={"MCS-101", "MCS-102", "MCS-201"}
    )


@pytest.fixture
def elective_requirement():
    """Provide an elective requirement for testing."""
    return ElectiveRequirement(
        requirement_id="CS-ELECTIVES",
        name="Computer Science Electives",
        eligible_courses={"MCS-102", "MCS-201", "MCS-301"},
        min_courses=2
    )


@pytest.fixture
def credit_requirement():
    """Provide a credit requirement for testing."""
    return CreditRequirement(
        requirement_id="CS-CREDITS",
        name="Computer Science Credits",
        eligible_courses={
            "MCS-101", "MCS-102", "MCS-201", "MCS-301"
        },
        min_credits=8.0
    )

@pytest.fixture
def empty_program():
    """Provide an empty academic degree program."""
    return DegreeProgram(
        program_id="CS-MAJOR",
        name="Computer Science",
        program_type=ProgramType.MAJOR,
        description="Computer science degree program."
    )


@pytest.fixture
def degree_program(
    empty_program,
    required_requirement,
    elective_requirement,
    credit_requirement
):
    """Provide a degree program containing all requirement types."""
    empty_program.add_requirement(required_requirement)
    empty_program.add_requirement(elective_requirement)
    empty_program.add_requirement(credit_requirement)

    return empty_program


@pytest.fixture
def empty_semester():
    """Provide an empty semester plan for testing."""
    return SemesterPlan(
        year=2027,
        semester="Fall",
        min_credits=8.0,
        max_credits=16.0
    )


@pytest.fixture
def populated_semester(empty_semester, cs1, discrete_math):
    """Provide a semester containing two scheduled courses."""
    empty_semester.add_course(cs1)
    empty_semester.add_course(discrete_math)

    return empty_semester

@pytest.fixture
def empty_academic_plan():
    """Provide an empty academic plan for testing."""
    return AcademicPlan(
        plan_id="PLAN-001",
        student_id="S001"
    )


@pytest.fixture
def fall_2027(cs1, discrete_math):
    """Provide a Fall 2027 semester with introductory courses."""
    semester = SemesterPlan(2027, "Fall", 0.0, 16.0)
    semester.add_course(cs1)
    semester.add_course(discrete_math)

    return semester


@pytest.fixture
def spring_2028(cs2):
    """Provide a Spring 2028 semester with Computer Science II."""
    semester = SemesterPlan(2028, "Spring", 0.0, 16.0)
    semester.add_course(cs2)

    return semester


@pytest.fixture
def fall_2028(cs3):
    """Provide a Fall 2028 semester with Algorithms."""
    semester = SemesterPlan(2028, "Fall", 0.0, 16.0)
    semester.add_course(cs3)

    return semester


@pytest.fixture
def populated_academic_plan(
    empty_academic_plan,
    fall_2027,
    spring_2028,
    fall_2028
):
    """Provide an academic plan with three semesters."""

    # Insert semesters out of order to test chronological sorting.
    empty_academic_plan.add_semester(fall_2028)
    empty_academic_plan.add_semester(fall_2027)
    empty_academic_plan.add_semester(spring_2028)

    return empty_academic_plan

@pytest.fixture
def empty_validation_result():
    """Provide an empty validation result for testing."""
    return ValidationResult()


@pytest.fixture
def prerequisite_issue():
    """Provide a missing prerequisite validation issue."""
    return ValidationIssue(
        issue_type=ValidationIssueType.MISSING_PREREQUISITE,
        message="MCS-301 requires MCS-102.",
        course_id="MCS-301",
        year=2027,
        semester="Fall"
    )


@pytest.fixture
def duplicate_issue():
    """Provide a duplicate course validation issue."""
    return ValidationIssue(
        issue_type=ValidationIssueType.DUPLICATE_COURSE,
        message="MCS-101 is already scheduled.",
        course_id="MCS-101",
        year=2028,
        semester="Spring"
    )


@pytest.fixture
def populated_validation_result(
    empty_validation_result,
    prerequisite_issue,
    duplicate_issue
):
    """Provide a validation result containing multiple issues."""
    empty_validation_result.add_issue(prerequisite_issue)
    empty_validation_result.add_issue(duplicate_issue)

    return empty_validation_result

@pytest.fixture
def validator(requirement_catalog):
    """Provide a validator using the test course catalog."""
    return PlanValidator(requirement_catalog)


@pytest.fixture
def planning_student(student_data):
    """Provide a student who has not completed any courses."""
    student_data["completed_courses"] = set()
    return Student(**student_data)

@pytest.fixture
def generator(requirement_catalog):
    """Provide a plan generator using the test course catalog."""
    return PlanGenerator(requirement_catalog)

@pytest.fixture
def full_cs_program():
    """Create a degree program requiring all four catalog courses."""
    program = DegreeProgram(
        program_id="FULL-CS",
        name="Computer Science",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="FULL-CS-CORE",
            name="Computer Science Core",
            required_courses={
                "MCS-101",
                "MCS-102",
                "MCS-201",
                "MCS-301"
            }
        )
    )

    return program

@pytest.fixture
def api_client(
    tmp_path,
    requirement_catalog,
    planning_student,
    full_cs_program
):
    """Provide an API client connected to an isolated test database."""
    database = DatabaseManager(tmp_path / "api_test.db")
    database.initialize_database()

    service = AcademicPlanningService(database)

    service.course_repository.add_courses(
        requirement_catalog.get_all_courses()
    )

    planning_student.min_credits_per_semester = 0

    service.student_repository.add_student(planning_student)
    service.program_repository.add_program(full_cs_program)

    # Redirect API requests to the isolated test database.
    app.dependency_overrides[get_planning_service] = lambda: service

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_planning_service, None)