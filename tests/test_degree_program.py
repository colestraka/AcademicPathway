"""Unit tests for academic degree programs."""

import pytest

from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)


def test_program_creation(empty_program):
    """Verify initialization of program attributes."""
    assert empty_program.program_id == "CS-MAJOR"
    assert empty_program.name == "Computer Science"
    assert empty_program.program_type == ProgramType.MAJOR
    assert empty_program.description == (
        "Computer science degree program."
    )
    assert empty_program.get_all_requirements() == []


@pytest.mark.parametrize(
    "program_type",
    [
        ProgramType.MAJOR,
        ProgramType.MINOR,
        ProgramType.GENERAL_EDUCATION
    ]
)
def test_valid_program_types(program_type):
    """Verify acceptance of all supported program types."""
    program = DegreeProgram(
        "PROG-001", "Test Program", program_type
    )

    assert program.program_type == program_type


@pytest.mark.parametrize(
    "program_id, name",
    [
        ("", "Test Program"),
        ("   ", "Test Program"),
        ("PROG-001", ""),
        ("PROG-001", "   ")
    ]
)
def test_invalid_program_attributes(program_id, name):
    """Verify rejection of empty program attributes."""
    with pytest.raises(ValueError):
        DegreeProgram(program_id, name, ProgramType.MAJOR)


def test_invalid_program_type():
    """Verify rejection of non-enum program types."""
    with pytest.raises(TypeError):
        DegreeProgram("PROG-001", "Test Program", "Major")


def test_program_attribute_normalization():
    """Verify removal of surrounding whitespace."""
    program = DegreeProgram(
        " PROG-001 ",
        " Test Program ",
        ProgramType.MAJOR,
        " Test Description "
    )

    assert program.program_id == "PROG-001"
    assert program.name == "Test Program"
    assert program.description == "Test Description"

def test_add_requirement(empty_program, required_requirement):
    """Verify addition of a degree requirement."""
    empty_program.add_requirement(required_requirement)

    assert empty_program.contains_requirement("CS-CORE")


def test_add_multiple_requirements(degree_program):
    """Verify storage of multiple requirement types."""
    assert len(degree_program.get_all_requirements()) == 3


def test_duplicate_requirement(
    degree_program, required_requirement
):
    """Verify rejection of duplicate requirement IDs."""
    with pytest.raises(ValueError):
        degree_program.add_requirement(required_requirement)


def test_invalid_requirement_type(empty_program):
    """Verify rejection of non-requirement objects."""
    with pytest.raises(TypeError):
        empty_program.add_requirement("Invalid Requirement")


def test_contains_existing_requirement(degree_program):
    """Verify detection of an existing requirement."""
    assert degree_program.contains_requirement("CS-CORE")


def test_contains_missing_requirement(degree_program):
    """Verify detection of a missing requirement."""
    assert not degree_program.contains_requirement("UNKNOWN")


def test_get_requirement(degree_program, required_requirement):
    """Verify retrieval by requirement ID."""
    assert degree_program.get_requirement(
        "CS-CORE"
    ) is required_requirement


def test_get_missing_requirement(degree_program):
    """Verify retrieval of a nonexistent requirement."""
    assert degree_program.get_requirement("UNKNOWN") is None


def test_get_all_requirements(degree_program):
    """Verify retrieval of all requirement IDs."""
    requirement_ids = {
        requirement.requirement_id
        for requirement in degree_program.get_all_requirements()
    }

    assert requirement_ids == {
        "CS-CORE",
        "CS-ELECTIVES",
        "CS-CREDITS"
    }


def test_remove_requirement(degree_program):
    """Verify removal of an existing requirement."""
    assert degree_program.remove_requirement("CS-CORE") is True
    assert not degree_program.contains_requirement("CS-CORE")


def test_remove_missing_requirement(degree_program):
    """Verify removal behavior for nonexistent requirements."""
    assert degree_program.remove_requirement("UNKNOWN") is False


def test_requirement_list_independence(degree_program):
    """Verify that modifying a returned list preserves the program."""
    requirements = degree_program.get_all_requirements()
    requirements.clear()

    assert len(degree_program.get_all_requirements()) == 3

def test_program_satisfied(
    degree_program, student, requirement_catalog
):
    """Verify satisfaction of all program requirements."""
    student.complete_course("MCS-201")

    assert degree_program.is_satisfied(
        student, requirement_catalog
    ) is True


def test_program_unsatisfied(
    degree_program, student, requirement_catalog
):
    """Verify that incomplete requirements prevent completion."""
    assert degree_program.is_satisfied(
        student, requirement_catalog
    ) is False


def test_empty_program_unsatisfied(
    empty_program, student, requirement_catalog
):
    """Verify that empty programs are not considered complete."""
    assert empty_program.is_satisfied(
        student, requirement_catalog
    ) is False


def test_get_satisfied_requirements(
    degree_program, student, requirement_catalog
):
    """Verify retrieval of satisfied requirements."""
    satisfied = degree_program.get_satisfied_requirements(
        student, requirement_catalog
    )

    assert len(satisfied) == 1
    assert satisfied[0].requirement_id == "CS-CREDITS"


def test_get_unsatisfied_requirements(
    degree_program, student, requirement_catalog
):
    """Verify retrieval of incomplete requirements."""
    unsatisfied = degree_program.get_unsatisfied_requirements(
        student, requirement_catalog
    )

    requirement_ids = {
        requirement.requirement_id
        for requirement in unsatisfied
    }

    assert requirement_ids == {"CS-CORE", "CS-ELECTIVES"}


def test_no_unsatisfied_requirements(
    degree_program, student, requirement_catalog
):
    """Verify that completed programs have no remaining requirements."""
    student.complete_course("MCS-201")

    assert degree_program.get_unsatisfied_requirements(
        student, requirement_catalog
    ) == []


def test_no_satisfied_requirements(
    degree_program, student, requirement_catalog
):
    """Verify evaluation of a student without completed courses."""
    student.completed_courses.clear()

    assert degree_program.get_satisfied_requirements(
        student, requirement_catalog
    ) == []


def test_partial_completion_percentage(
    degree_program, student, requirement_catalog
):
    """Verify percentage calculation for partial completion."""
    percentage = degree_program.get_completion_percentage(
        student, requirement_catalog
    )

    assert percentage == pytest.approx(100 / 3)


def test_full_completion_percentage(
    degree_program, student, requirement_catalog
):
    """Verify percentage calculation for a completed program."""
    student.complete_course("MCS-201")

    assert degree_program.get_completion_percentage(
        student, requirement_catalog
    ) == 100.0


def test_zero_completion_percentage(
    degree_program, student, requirement_catalog
):
    """Verify percentage calculation without completed courses."""
    student.completed_courses.clear()

    assert degree_program.get_completion_percentage(
        student, requirement_catalog
    ) == 0.0


def test_empty_program_completion_percentage(
    empty_program, student, requirement_catalog
):
    """Verify percentage calculation for an empty program."""
    assert empty_program.get_completion_percentage(
        student, requirement_catalog
    ) == 0.0

def test_validate_program(degree_program, requirement_catalog):
    """Verify validation of a correctly configured program."""
    degree_program.validate(requirement_catalog)


def test_validate_empty_program(
    empty_program, requirement_catalog
):
    """Verify rejection of programs without requirements."""
    with pytest.raises(ValueError, match="no requirements"):
        empty_program.validate(requirement_catalog)


def test_validate_invalid_required_courses(
    empty_program, requirement_catalog
):
    """Verify detection of invalid required course references."""
    requirement = RequiredCourseRequirement(
        "REQ-001",
        "Invalid Core",
        {"MCS-999"}
    )

    empty_program.add_requirement(requirement)

    with pytest.raises(ValueError, match="MCS-999"):
        empty_program.validate(requirement_catalog)


def test_validate_invalid_electives(
    empty_program, requirement_catalog
):
    """Verify detection of invalid elective references."""
    requirement = ElectiveRequirement(
        "REQ-001",
        "Invalid Electives",
        {"MCS-101", "MCS-999"},
        1
    )

    empty_program.add_requirement(requirement)

    with pytest.raises(ValueError, match="MCS-999"):
        empty_program.validate(requirement_catalog)


def test_validate_impossible_credits(
    empty_program, requirement_catalog
):
    """Verify detection of impossible credit requirements."""
    requirement = CreditRequirement(
        "REQ-001",
        "Invalid Credits",
        {"MCS-101"},
        8.0
    )

    empty_program.add_requirement(requirement)

    with pytest.raises(ValueError, match="only"):
        empty_program.validate(requirement_catalog)


def test_validate_mixed_requirements(
    degree_program, requirement_catalog
):
    """Verify validation across different requirement subclasses."""
    invalid_requirement = CreditRequirement(
        "INVALID-CREDITS",
        "Impossible Credits",
        {"MCS-101"},
        100.0
    )

    degree_program.add_requirement(invalid_requirement)

    with pytest.raises(ValueError, match="INVALID-CREDITS"):
        degree_program.validate(requirement_catalog)