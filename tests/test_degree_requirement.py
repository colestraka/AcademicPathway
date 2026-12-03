"""Unit tests for academic degree requirements."""

import pytest

from models.degree_requirement import (
    DegreeRequirement,
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)


def test_abstract_class_instantiation():
    """Verify that the abstract parent cannot be instantiated."""
    with pytest.raises(TypeError):
        DegreeRequirement("REQ-001", "Test Requirement")


def test_incomplete_subclass():
    """Verify that subclasses must implement abstract methods."""

    class IncompleteRequirement(DegreeRequirement):
        pass

    with pytest.raises(TypeError):
        IncompleteRequirement("REQ-001", "Test Requirement")


def test_inherited_attributes(required_requirement):
    """Verify that subclasses inherit shared attributes."""
    assert required_requirement.requirement_id == "CS-CORE"
    assert required_requirement.name == "Computer Science Core"
    assert required_requirement.description == ""


@pytest.mark.parametrize(
    "requirement_id, name",
    [
        ("", "Test Requirement"),
        ("   ", "Test Requirement"),
        ("REQ-001", ""),
        ("REQ-001", "   ")
    ]
)
def test_invalid_shared_attributes(requirement_id, name):
    """Verify validation inherited from the abstract parent."""
    with pytest.raises(ValueError):
        RequiredCourseRequirement(
            requirement_id,
            name,
            {"MCS-101"}
        )

def test_required_courses_satisfied(
    required_requirement, student, requirement_catalog
):
    """Verify satisfaction when every required course is completed."""
    student.complete_course("MCS-201")

    assert required_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_required_courses_partially_satisfied(
    required_requirement, student, requirement_catalog
):
    """Verify that partial completion is insufficient."""
    assert required_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_required_courses_none_completed(
    required_requirement, student, requirement_catalog
):
    """Verify evaluation when no courses are completed."""
    student.completed_courses.clear()

    assert required_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_required_courses_extra_courses(
    required_requirement, student, requirement_catalog
):
    """Verify that additional courses do not affect satisfaction."""
    student.complete_course("MCS-201")
    student.complete_course("MCS-301")

    assert required_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_empty_required_courses():
    """Verify that empty required course sets are rejected."""
    with pytest.raises(ValueError):
        RequiredCourseRequirement(
            "REQ-001", "Test Requirement", set()
        )


def test_required_courses_defensive_copy():
    """Verify that the original set cannot modify the requirement."""
    courses = {"MCS-101", "MCS-102"}

    requirement = RequiredCourseRequirement(
        "REQ-001", "Test Requirement", courses
    )

    courses.clear()

    assert requirement.required_courses == {"MCS-101", "MCS-102"}

def test_elective_requirement_satisfied(
    elective_requirement, student, requirement_catalog
):
    """Verify satisfaction at the minimum course count."""
    student.complete_course("MCS-201")

    assert elective_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_elective_requirement_unsatisfied(
    elective_requirement, student, requirement_catalog
):
    """Verify that insufficient electives do not satisfy the requirement."""
    assert elective_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_elective_requirement_exceeds_minimum(
    elective_requirement, student, requirement_catalog
):
    """Verify satisfaction when more electives than required are completed."""
    student.complete_course("MCS-201")
    student.complete_course("MCS-301")

    assert elective_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_elective_requirement_unrelated_courses(
    elective_requirement, student, requirement_catalog
):
    """Verify that unrelated completed courses do not count."""
    student.completed_courses = {"MCS-101", "MUS-101"}

    assert elective_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


@pytest.mark.parametrize("minimum", [0, -1, 4])
def test_invalid_elective_minimum(minimum):
    """Verify rejection of invalid minimum course counts."""
    with pytest.raises(ValueError):
        ElectiveRequirement(
            "REQ-001",
            "Test Requirement",
            {"A", "B", "C"},
            minimum
        )


def test_empty_eligible_electives():
    """Verify rejection of empty eligible course sets."""
    with pytest.raises(ValueError):
        ElectiveRequirement(
            "REQ-001", "Test Requirement", set(), 1
        )


def test_elective_defensive_copy():
    """Verify defensive copying of eligible courses."""
    courses = {"A", "B", "C"}

    requirement = ElectiveRequirement(
        "REQ-001", "Test Requirement", courses, 2
    )

    courses.clear()

    assert requirement.eligible_courses == {"A", "B", "C"}

def test_credit_requirement_satisfied(
    credit_requirement, student, requirement_catalog
):
    """Verify satisfaction at the exact credit minimum."""
    assert credit_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_credit_requirement_unsatisfied(
    credit_requirement, student, requirement_catalog
):
    """Verify that insufficient credits do not satisfy the requirement."""
    student.remove_completed_course("MCS-102")

    assert credit_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_credit_requirement_exceeds_minimum(
    credit_requirement, student, requirement_catalog
):
    """Verify satisfaction above the minimum credits."""
    student.complete_course("MCS-201")

    assert credit_requirement.is_satisfied(
        student, requirement_catalog
    ) is True


def test_credit_requirement_no_completed_courses(
    credit_requirement, student, requirement_catalog
):
    """Verify evaluation when no credits have been completed."""
    student.completed_courses.clear()

    assert credit_requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_credit_requirement_unrelated_courses(
    student, requirement_catalog
):
    """Verify that only eligible course credits are counted."""
    requirement = CreditRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-201"},
        8.0
    )

    assert requirement.is_satisfied(
        student, requirement_catalog
    ) is False


def test_credit_requirement_missing_course(
    student, requirement_catalog
):
    """Verify that missing eligible course records raise an exception."""
    student.complete_course("MCS-999")

    requirement = CreditRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-999"},
        4.0
    )

    with pytest.raises(ValueError):
        requirement.is_satisfied(student, requirement_catalog)


@pytest.mark.parametrize(
    "minimum",
    [0.0, -1.0, float("inf"), float("-inf"), float("nan")]
)
def test_invalid_credit_minimum(minimum):
    """Verify rejection of invalid minimum credit values."""
    with pytest.raises(ValueError):
        CreditRequirement(
            "REQ-001", "Test Requirement", {"A"}, minimum
        )


def test_empty_credit_eligible_courses():
    """Verify rejection of empty eligible course sets."""
    with pytest.raises(ValueError):
        CreditRequirement(
            "REQ-001", "Test Requirement", set(), 4.0
        )


def test_credit_defensive_copy():
    """Verify defensive copying of eligible course sets."""
    courses = {"A", "B"}

    requirement = CreditRequirement(
        "REQ-001", "Test Requirement", courses, 4.0
    )

    courses.clear()

    assert requirement.eligible_courses == {"A", "B"}

def test_requirement_inheritance(
    required_requirement,
    elective_requirement,
    credit_requirement
):
    """Verify that every requirement inherits from DegreeRequirement."""
    requirements = [
        required_requirement,
        elective_requirement,
        credit_requirement
    ]

    for requirement in requirements:
        assert isinstance(requirement, DegreeRequirement)


def test_polymorphic_evaluation(
    required_requirement,
    elective_requirement,
    credit_requirement,
    student,
    requirement_catalog
):
    """Verify evaluation through a shared polymorphic interface."""
    requirements: list[DegreeRequirement] = [
        required_requirement,
        elective_requirement,
        credit_requirement
    ]

    results = [
        requirement.is_satisfied(student, requirement_catalog)
        for requirement in requirements
    ]

    assert results == [False, False, True]


def test_all_requirements_satisfied(
    required_requirement,
    elective_requirement,
    credit_requirement,
    student,
    requirement_catalog
):
    """Verify that all requirement types can be satisfied together."""
    student.complete_course("MCS-201")

    requirements: list[DegreeRequirement] = [
        required_requirement,
        elective_requirement,
        credit_requirement
    ]

    assert all(
        requirement.is_satisfied(student, requirement_catalog)
        for requirement in requirements
    )

def test_validate_required_courses(
    required_requirement, requirement_catalog
):
    """Verify validation of existing required courses."""
    required_requirement.validate(requirement_catalog)


def test_validate_missing_required_course(requirement_catalog):
    """Verify rejection of missing required courses."""
    requirement = RequiredCourseRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-999"}
    )

    with pytest.raises(ValueError, match="MCS-999"):
        requirement.validate(requirement_catalog)

def test_validate_elective_courses(
    elective_requirement, requirement_catalog
):
    """Verify validation of existing elective courses."""
    elective_requirement.validate(requirement_catalog)


def test_validate_missing_elective_course(requirement_catalog):
    """Verify rejection of missing eligible electives."""
    requirement = ElectiveRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-999"},
        1
    )

    with pytest.raises(ValueError, match="MCS-999"):
        requirement.validate(requirement_catalog)

def test_validate_credit_requirement(
    credit_requirement, requirement_catalog
):
    """Verify validation of a feasible credit requirement."""
    credit_requirement.validate(requirement_catalog)


def test_validate_missing_credit_course(requirement_catalog):
    """Verify rejection of missing eligible credit courses."""
    requirement = CreditRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-999"},
        4.0
    )

    with pytest.raises(ValueError, match="MCS-999"):
        requirement.validate(requirement_catalog)


def test_validate_impossible_credit_requirement(
    requirement_catalog
):
    """Verify rejection of an impossible credit requirement."""
    requirement = CreditRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-102"},
        12.0
    )

    with pytest.raises(ValueError, match="only"):
        requirement.validate(requirement_catalog)


def test_validate_exact_available_credits(requirement_catalog):
    """Verify acceptance of the maximum available credits."""
    requirement = CreditRequirement(
        "REQ-001",
        "Test Requirement",
        {"MCS-101", "MCS-102"},
        8.0
    )

    requirement.validate(requirement_catalog)