"""Test persistent storage and retrieval of student profiles."""

import sqlite3

import pytest

from database.connection import DatabaseManager
from repositories.course_repository import CourseRepository
from repositories.student_repository import StudentRepository
from copy import deepcopy

@pytest.fixture
def student_repository(tmp_path, cs1, cs2):
    """Create an isolated database with prerequisite courses."""
    database = DatabaseManager(tmp_path / "test.db")
    database.initialize_database()

    course_repository = CourseRepository(database)
    course_repository.add_courses([cs1, cs2])

    return StudentRepository(database)


def test_add_and_get_student(student_repository, student):
    """Verify a complete student profile survives storage."""
    student_repository.add_student(student)

    retrieved = student_repository.get_student(student.student_id)

    assert retrieved is not None
    assert retrieved.student_id == student.student_id
    assert retrieved.name == student.name
    assert set(retrieved.majors) == set(student.majors)
    assert set(retrieved.minors) == set(student.minors)
    assert retrieved.completed_courses == student.completed_courses
    assert retrieved.graduation_year == student.graduation_year

    assert (
        retrieved.graduation_semester
        == student.graduation_semester
    )

    assert (
        retrieved.min_credits_per_semester
        == student.min_credits_per_semester
    )

    assert (
        retrieved.max_credits_per_semester
        == student.max_credits_per_semester
    )


def test_get_missing_student(student_repository):
    """Verify missing students return None."""
    assert student_repository.get_student("UNKNOWN") is None


def test_add_duplicate_student(student_repository, student):
    """Verify duplicate student identifiers are rejected."""
    student_repository.add_student(student)

    with pytest.raises(sqlite3.IntegrityError):
        student_repository.add_student(student)


def test_student_without_metadata(student_repository, student):
    """Verify empty academic collections are preserved."""
    student.majors = []
    student.minors = []
    student.completed_courses = set()

    student_repository.add_student(student)

    retrieved = student_repository.get_student(student.student_id)

    assert retrieved is not None
    assert retrieved.majors == []
    assert retrieved.minors == []
    assert retrieved.completed_courses == set()


def test_failed_student_insert_rolls_back(
    student_repository,
    student
):
    """Verify unknown completed courses prevent partial storage."""
    student.completed_courses.add("UNKNOWN")

    with pytest.raises(sqlite3.IntegrityError):
        student_repository.add_student(student)

    assert student_repository.get_student(student.student_id) is None

def test_get_all_students(student_repository, student):
    """Verify multiple students are retrieved independently."""
    second_student = deepcopy(student)
    second_student.student_id = "S002"
    second_student.majors = ["Mathematics"]
    second_student.minors = []
    second_student.completed_courses = set()

    student_repository.add_student(student)
    student_repository.add_student(second_student)

    students = student_repository.get_all_students()

    assert len(students) == 2
    assert students[0].student_id == student.student_id
    assert students[1].student_id == "S002"
    assert set(students[0].majors) == set(student.majors)
    assert students[1].majors == ["Mathematics"]
    assert students[1].minors == []
    assert students[1].completed_courses == set()


def test_get_all_students_empty(student_repository):
    """Verify an empty database returns an empty list."""
    assert student_repository.get_all_students() == []


def test_update_student(student_repository, student):
    """Verify student information and metadata can be updated."""
    student_repository.add_student(student)

    student.name = "Updated Student"
    student.majors = ["Mathematics"]
    student.minors = []
    student.completed_courses = {"MCS-101"}
    student.graduation_year = 2029
    student.graduation_semester = "Spring"
    student.min_credits_per_semester = 8
    student.max_credits_per_semester = 16

    assert student_repository.update_student(student)

    retrieved = student_repository.get_student(student.student_id)

    assert retrieved is not None
    assert retrieved.name == "Updated Student"
    assert retrieved.majors == ["Mathematics"]
    assert retrieved.minors == []
    assert retrieved.completed_courses == {"MCS-101"}
    assert retrieved.graduation_year == 2029
    assert retrieved.graduation_semester == "Spring"
    assert retrieved.min_credits_per_semester == 8
    assert retrieved.max_credits_per_semester == 16


def test_update_missing_student(student_repository, student):
    """Verify updating a missing student returns False."""
    assert not student_repository.update_student(student)


def test_failed_update_rolls_back(student_repository, student):
    """Verify failed updates preserve the original information."""
    student_repository.add_student(student)

    original_name = student.name
    original_courses = student.completed_courses.copy()
    original_majors = set(student.majors)

    student.name = "Invalid Update"
    student.majors = ["Mathematics"]
    student.completed_courses.add("UNKNOWN")

    with pytest.raises(sqlite3.IntegrityError):
        student_repository.update_student(student)

    retrieved = student_repository.get_student(student.student_id)

    assert retrieved is not None
    assert retrieved.name == original_name
    assert retrieved.completed_courses == original_courses
    assert set(retrieved.majors) == original_majors


def test_remove_student(student_repository, student):
    """Verify deletion removes metadata but preserves courses."""
    student_repository.add_student(student)

    assert student_repository.remove_student(student.student_id)
    assert student_repository.get_student(student.student_id) is None

    with student_repository.database.get_connection() as connection:
        for table in (
            "student_majors",
            "student_minors",
            "student_completed_courses"
        ):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0

        course_count = connection.execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0]

        assert course_count == 2


def test_remove_missing_student(student_repository):
    """Verify deleting a missing student returns False."""
    assert not student_repository.remove_student("UNKNOWN")