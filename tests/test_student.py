"""Unit tests for the Student model."""

import pytest

from models.student import Student
from models.course_catalog import CourseCatalog


def test_student_creation(student):
    """Verify that student attributes are initialized correctly."""
    assert student.student_id == "S001"
    assert student.name == "Test Student"
    assert student.majors == ["Computer Science", "Music"]
    assert student.minors == ["Religion"]
    assert student.completed_courses == {"MCS-101", "MCS-102"}
    assert student.graduation_year == 2028
    assert student.graduation_semester == "Fall"
    assert student.min_credits_per_semester == 12.0
    assert student.max_credits_per_semester == 18.0


def test_student_defensive_copying(student_data):
    """Verify that external collections cannot modify student data."""
    student = Student(**student_data)

    student_data["majors"].append("Mathematics")
    student_data["minors"].clear()
    student_data["completed_courses"].add("MCS-301")

    assert student.majors == ["Computer Science", "Music"]
    assert student.minors == ["Religion"]
    assert student.completed_courses == {"MCS-101", "MCS-102"}

@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("student_id", ""),
        ("student_id", "   "),
        ("name", ""),
        ("name", "   "),
        ("graduation_year", 0),
        ("graduation_year", -1),
        ("graduation_semester", "Summer"),
        ("graduation_semester", "Banana"),
        ("min_credits_per_semester", -1.0),
        ("max_credits_per_semester", 0.0),
        ("max_credits_per_semester", -1.0),
        ("min_credits_per_semester", 20.0)
    ]
)
def test_invalid_student_data(student_data, field, invalid_value):
    """Verify that invalid student data raises a ValueError."""
    student_data[field] = invalid_value

    with pytest.raises(ValueError):
        Student(**student_data)

@pytest.mark.parametrize(
    "semester, expected",
    [
        ("fall", "Fall"),
        ("FALL", "Fall"),
        (" spring ", "Spring"),
        ("SPRING", "Spring")
    ]
)
def test_semester_normalization(student_data, semester, expected):
    """Verify normalization of graduation semester names."""
    student_data["graduation_semester"] = semester

    student = Student(**student_data)

    assert student.graduation_semester == expected


def test_equal_credit_limits(student_data):
    """Verify that equal minimum and maximum credits are allowed."""
    student_data["min_credits_per_semester"] = 16.0
    student_data["max_credits_per_semester"] = 16.0

    student = Student(**student_data)

    assert student.min_credits_per_semester == 16.0
    assert student.max_credits_per_semester == 16.0


def test_zero_minimum_credits(student_data):
    """Verify that zero minimum credits are allowed."""
    student_data["min_credits_per_semester"] = 0.0

    student = Student(**student_data)

    assert student.min_credits_per_semester == 0.0


def test_undeclared_student(student_data):
    """Verify that students may have no declared majors or minors."""
    student_data["majors"] = []
    student_data["minors"] = []

    student = Student(**student_data)

    assert student.majors == []
    assert student.minors == []

def test_complete_course(student):
    """Verify that a course can be marked as completed."""
    student.complete_course("MCS-201")

    assert "MCS-201" in student.completed_courses


def test_complete_duplicate_course(student):
    """Verify that duplicate completed courses are not added."""
    student.complete_course("MCS-101")

    assert len(student.completed_courses) == 2


def test_complete_empty_course(student):
    """Verify that an empty course ID is rejected."""
    with pytest.raises(ValueError):
        student.complete_course(" ")


def test_has_completed_course(student):
    """Verify completed course membership checks."""
    assert student.has_completed_course("MCS-101") is True
    assert student.has_completed_course("MCS-301") is False


def test_remove_completed_course(student):
    """Verify that a completed course can be removed."""
    assert student.remove_completed_course("MCS-101") is True
    assert student.has_completed_course("MCS-101") is False


def test_remove_missing_completed_course(student):
    """Verify removal of a course that has not been completed."""
    assert student.remove_completed_course("MCS-999") is False

def test_add_major(student):
    """Verify that a new major can be added."""
    assert student.add_major("Mathematics") is True
    assert "Mathematics" in student.majors


def test_add_duplicate_major(student):
    """Verify that duplicate majors are not added."""
    assert student.add_major("Computer Science") is False
    assert len(student.majors) == 2


def test_add_empty_major(student):
    """Verify that empty major names are rejected."""
    with pytest.raises(ValueError):
        student.add_major(" ")


def test_remove_major(student):
    """Verify that an existing major can be removed."""
    assert student.remove_major("Music") is True
    assert "Music" not in student.majors


def test_remove_missing_major(student):
    """Verify removal of a major that is not declared."""
    assert student.remove_major("Mathematics") is False


def test_add_minor(student):
    """Verify that a new minor can be added."""
    assert student.add_minor("Mathematics") is True
    assert "Mathematics" in student.minors


def test_add_duplicate_minor(student):
    """Verify that duplicate minors are not added."""
    assert student.add_minor("Religion") is False
    assert len(student.minors) == 1


def test_add_empty_minor(student):
    """Verify that empty minor names are rejected."""
    with pytest.raises(ValueError):
        student.add_minor(" ")


def test_remove_minor(student):
    """Verify that an existing minor can be removed."""
    assert student.remove_minor("Religion") is True
    assert "Religion" not in student.minors


def test_remove_missing_minor(student):
    """Verify removal of a minor that is not declared."""
    assert student.remove_minor("Mathematics") is False

def test_get_completed_credits(student, cs1, cs2):
    """Verify calculation of total completed credits."""
    catalog = CourseCatalog()
    catalog.add_course(cs1)
    catalog.add_course(cs2)

    assert student.get_completed_credits(catalog) == 8.0


def test_get_completed_credits_empty(student):
    """Verify that no completed courses produces zero credits."""
    student.completed_courses.clear()
    catalog = CourseCatalog()

    assert student.get_completed_credits(catalog) == 0.0


def test_get_completed_credits_missing_course(student, cs1):
    """Verify that missing completed courses raise an exception."""
    catalog = CourseCatalog()
    catalog.add_course(cs1)

    with pytest.raises(ValueError):
        student.get_completed_credits(catalog)


def test_get_completed_credits_after_adding(
    student, cs1, cs2, discrete_math
):
    """Verify that newly completed courses update total credits."""
    catalog = CourseCatalog()
    catalog.add_course(cs1)
    catalog.add_course(cs2)
    catalog.add_course(discrete_math)

    student.complete_course("MCS-201")

    assert student.get_completed_credits(catalog) == 12.0