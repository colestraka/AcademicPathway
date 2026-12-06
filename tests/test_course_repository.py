"""Test persistent storage and retrieval of academic courses."""

import sqlite3

import pytest

from database.connection import DatabaseManager
from models.course import Course
from repositories.course_repository import CourseRepository


@pytest.fixture
def course_repository(tmp_path):
    """Create an isolated database for each test."""
    database = DatabaseManager(tmp_path / "test.db")
    database.initialize_database()

    return CourseRepository(database)


def test_add_and_get_course(course_repository, cs1):
    """Verify a course can be saved and reconstructed."""
    course_repository.add_course(cs1)

    retrieved = course_repository.get_course(cs1.course_id)

    assert retrieved is not None
    assert retrieved.course_id == cs1.course_id
    assert retrieved.name == cs1.name
    assert retrieved.credits == cs1.credits
    assert retrieved.prerequisites == cs1.prerequisites
    assert retrieved.requirements == cs1.requirements

    assert set(retrieved.offered_semesters) == set(
        cs1.offered_semesters
    )


def test_get_missing_course(course_repository):
    """Verify missing courses return None."""
    assert course_repository.get_course("UNKNOWN") is None


def test_add_duplicate_course(course_repository, cs1):
    """Verify duplicate course identifiers are rejected."""
    course_repository.add_course(cs1)

    with pytest.raises(sqlite3.IntegrityError):
        course_repository.add_course(cs1)


def test_save_course_with_prerequisites(
    course_repository,
    cs1,
    cs2
):
    """Verify prerequisite relationships are preserved."""
    course_repository.add_course(cs1)
    course_repository.add_course(cs2)

    retrieved = course_repository.get_course(cs2.course_id)

    assert retrieved is not None
    assert retrieved.prerequisites == [cs1.course_id]


def test_failed_insert_rolls_back(course_repository, cs2):
    """Verify failed transactions do not leave partial records."""
    # CS II references CS I, which has not been inserted.
    with pytest.raises(sqlite3.IntegrityError):
        course_repository.add_course(cs2)

    assert course_repository.get_course(cs2.course_id) is None

def test_get_all_courses(course_repository, cs1, cs2):
    """Verify all courses and metadata are retrieved."""
    course_repository.add_courses([cs2, cs1])

    courses = course_repository.get_all_courses()

    assert len(courses) == 2
    assert courses[0].course_id == cs1.course_id
    assert courses[1].course_id == cs2.course_id
    assert courses[1].prerequisites == [cs1.course_id]


def test_get_all_courses_empty(course_repository):
    """Verify an empty database returns an empty list."""
    assert course_repository.get_all_courses() == []


def test_update_course(course_repository, cs1):
    """Verify core information and metadata can be updated."""
    course_repository.add_course(cs1)

    cs1.name = "Introduction to Computer Science"
    cs1.credits = 3.0
    cs1.offered_semesters = ["Fall"]
    cs1.requirements = ["Updated Requirement"]

    assert course_repository.update_course(cs1)

    retrieved = course_repository.get_course(cs1.course_id)

    assert retrieved is not None
    assert retrieved.name == cs1.name
    assert retrieved.credits == 3.0
    assert retrieved.offered_semesters == ["Fall"]
    assert retrieved.requirements == ["Updated Requirement"]


def test_update_missing_course(course_repository, cs1):
    """Verify updating a missing course returns False."""
    assert not course_repository.update_course(cs1)


def test_remove_course(course_repository, cs1):
    """Verify course deletion removes associated metadata."""
    course_repository.add_course(cs1)

    assert course_repository.remove_course(cs1.course_id)
    assert course_repository.get_course(cs1.course_id) is None

    with course_repository.database.get_connection() as connection:
        for table in ("course_availability", "course_requirements"):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0


def test_remove_required_prerequisite(
    course_repository,
    cs1,
    cs2
):
    """Verify referenced prerequisite courses cannot be deleted."""
    course_repository.add_courses([cs1, cs2])

    with pytest.raises(sqlite3.IntegrityError):
        course_repository.remove_course(cs1.course_id)

    assert course_repository.get_course(cs1.course_id) is not None


def test_add_courses_unordered(course_repository, cs1, cs2):
    """Verify bulk insertion supports unordered prerequisites."""
    course_repository.add_courses([cs2, cs1])

    retrieved = course_repository.get_course(cs2.course_id)

    assert retrieved is not None
    assert retrieved.prerequisites == [cs1.course_id]


def test_add_courses_rolls_back(course_repository, cs1, cs2):
    """Verify failed bulk insertion leaves no partial records."""
    cs2.prerequisites = ["UNKNOWN"]

    with pytest.raises(sqlite3.IntegrityError):
        course_repository.add_courses([cs1, cs2])

    assert course_repository.get_all_courses() == []