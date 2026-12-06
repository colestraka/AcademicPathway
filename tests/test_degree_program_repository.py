"""Test persistent storage and retrieval of degree programs."""

import sqlite3

import pytest

from database.connection import DatabaseManager
from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)
from repositories.course_repository import CourseRepository
from repositories.degree_program_repository import (
    DegreeProgramRepository
)


@pytest.fixture
def program_repository(tmp_path, requirement_catalog):
    """Create an isolated database containing academic courses."""
    database = DatabaseManager(tmp_path / "test.db")
    database.initialize_database()

    course_repository = CourseRepository(database)
    course_repository.add_courses(
        requirement_catalog.get_all_courses()
    )

    return DegreeProgramRepository(database)


def test_add_and_get_program(
    program_repository,
    degree_program
):
    """Verify program information survives database storage."""
    program_repository.add_program(degree_program)

    retrieved = program_repository.get_program(
        degree_program.program_id
    )

    assert retrieved is not None
    assert retrieved.program_id == degree_program.program_id
    assert retrieved.name == degree_program.name
    assert retrieved.program_type == degree_program.program_type
    assert retrieved.description == degree_program.description

    assert len(retrieved.get_all_requirements()) == 3


def test_requirement_subclasses(
    program_repository,
    degree_program
):
    """Verify all requirement subclasses are reconstructed."""
    program_repository.add_program(degree_program)

    retrieved = program_repository.get_program(
        degree_program.program_id
    )

    assert retrieved is not None

    for original in degree_program.get_all_requirements():
        restored = retrieved.get_requirement(
            original.requirement_id
        )

        assert type(restored) is type(original)
        assert restored.name == original.name
        assert restored.description == original.description

        if isinstance(original, RequiredCourseRequirement):
            assert (
                restored.required_courses
                == original.required_courses
            )

        elif isinstance(original, ElectiveRequirement):
            assert (
                restored.eligible_courses
                == original.eligible_courses
            )
            assert restored.min_courses == original.min_courses

        elif isinstance(original, CreditRequirement):
            assert (
                restored.eligible_courses
                == original.eligible_courses
            )
            assert restored.min_credits == original.min_credits


def test_get_missing_program(program_repository):
    """Verify missing programs return None."""
    assert program_repository.get_program("UNKNOWN") is None


def test_get_all_programs(program_repository):
    """Verify identical requirement IDs remain independent."""
    first = DegreeProgram(
        program_id="PROGRAM-A",
        name="First Program",
        program_type=ProgramType.MAJOR
    )

    second = DegreeProgram(
        program_id="PROGRAM-B",
        name="Second Program",
        program_type=ProgramType.MINOR
    )

    first.add_requirement(
        RequiredCourseRequirement(
            requirement_id="CORE",
            name="Core Courses",
            required_courses={"MCS-101"}
        )
    )

    second.add_requirement(
        RequiredCourseRequirement(
            requirement_id="CORE",
            name="Core Courses",
            required_courses={"MCS-102"}
        )
    )

    program_repository.add_program(first)
    program_repository.add_program(second)

    programs = program_repository.get_all_programs()

    assert len(programs) == 2

    assert (
        programs[0].get_requirement("CORE").required_courses
        == {"MCS-101"}
    )

    assert (
        programs[1].get_requirement("CORE").required_courses
        == {"MCS-102"}
    )


def test_update_program(
    program_repository,
    degree_program
):
    """Verify updates replace the existing requirements."""
    program_repository.add_program(degree_program)

    degree_program.name = "Updated Computer Science"

    for requirement in degree_program.get_all_requirements():
        degree_program.remove_requirement(
            requirement.requirement_id
        )

    degree_program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="NEW-CORE",
            name="Updated Core",
            required_courses={"MCS-101"}
        )
    )

    assert program_repository.update_program(degree_program)

    retrieved = program_repository.get_program(
        degree_program.program_id
    )

    assert retrieved is not None
    assert retrieved.name == "Updated Computer Science"
    assert len(retrieved.get_all_requirements()) == 1
    assert retrieved.contains_requirement("NEW-CORE")


def test_remove_program(
    program_repository,
    degree_program
):
    """Verify cascading deletion preserves the course catalog."""
    program_repository.add_program(degree_program)

    assert program_repository.remove_program(
        degree_program.program_id
    )

    assert program_repository.get_program(
        degree_program.program_id
    ) is None

    with program_repository.database.get_connection() as connection:
        for table in (
            "degree_requirements",
            "degree_requirement_courses"
        ):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0

        course_count = connection.execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0]

        assert course_count == 4


def test_failed_program_insert_rolls_back(program_repository):
    """Verify invalid course references prevent partial storage."""
    program = DegreeProgram(
        program_id="INVALID",
        name="Invalid Program",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="INVALID-CORE",
            name="Invalid Requirement",
            required_courses={"UNKNOWN"}
        )
    )

    with pytest.raises(sqlite3.IntegrityError):
        program_repository.add_program(program)

    assert program_repository.get_program("INVALID") is None


def test_retrieved_program_preserves_behavior(
    program_repository,
    degree_program,
    student,
    requirement_catalog
):
    """Verify reconstructed programs preserve academic behavior."""
    program_repository.add_program(degree_program)

    retrieved = program_repository.get_program(
        degree_program.program_id
    )

    assert retrieved is not None

    retrieved.validate(requirement_catalog)

    assert retrieved.is_satisfied(
        student,
        requirement_catalog
    ) == degree_program.is_satisfied(
        student,
        requirement_catalog
    )

    original_unsatisfied = {
        requirement.requirement_id
        for requirement in degree_program.get_unsatisfied_requirements(
            student,
            requirement_catalog
        )
    }

    retrieved_unsatisfied = {
        requirement.requirement_id
        for requirement in retrieved.get_unsatisfied_requirements(
            student,
            requirement_catalog
        )
    }

    assert retrieved_unsatisfied == original_unsatisfied