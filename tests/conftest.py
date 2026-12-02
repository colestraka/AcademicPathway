"""Shared Pytest fixtures for academic planning tests.

Provides reusable sample courses and other academic objects
for consistent testing across multiple test modules.
"""

import pytest

from models.course import Course
from models.student import Student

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