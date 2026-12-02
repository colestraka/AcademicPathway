"""Unit tests for the CourseCatalog model.

Tests course insertion, removal, retrieval, filtering,
duplicate detection, and prerequisite eligibility.
"""

import pytest

from models.course_catalog import CourseCatalog


@pytest.fixture
def catalog() -> CourseCatalog:
    """Create an empty course catalog for testing."""
    return CourseCatalog()


@pytest.fixture
def populated_catalog(cs1, cs2, cs3) -> CourseCatalog:
    """Create a catalog containing multiple sample courses."""
    catalog = CourseCatalog()

    catalog.add_course(cs1)
    catalog.add_course(cs2)
    catalog.add_course(cs3)

    return catalog


def test_empty_catalog(catalog):
    """Verify that a new catalog contains no courses."""
    assert catalog.get_all_courses() == []


def test_add_course(catalog, cs1):
    """Verify that a course can be added successfully."""
    catalog.add_course(cs1)

    assert catalog.contains_course(cs1.course_id)
    assert catalog.get_course(cs1.course_id) is cs1


def test_add_multiple_courses(populated_catalog):
    """Verify that multiple courses can coexist in the catalog."""
    assert len(populated_catalog.get_all_courses()) == 3


def test_duplicate_course(catalog, cs1):
    """Verify that duplicate course IDs are rejected."""
    catalog.add_course(cs1)

    with pytest.raises(ValueError):
        catalog.add_course(cs1)

    # A failed insertion should leave the catalog unchanged.
    assert len(catalog.get_all_courses()) == 1


def test_contains_course(populated_catalog):
    """Verify membership checks for existing and missing courses."""
    assert populated_catalog.contains_course("MCS-101")
    assert not populated_catalog.contains_course("MCS-999")


def test_get_course(populated_catalog, cs1):
    """Verify retrieval of an existing course."""
    assert populated_catalog.get_course("MCS-101") is cs1


def test_get_missing_course(catalog):
    """Verify that retrieving a missing course returns None."""
    assert catalog.get_course("MCS-999") is None


def test_get_all_courses(populated_catalog, cs1, cs2, cs3):
    """Verify retrieval of every course in the catalog."""
    courses = populated_catalog.get_all_courses()

    assert len(courses) == 3
    assert cs1 in courses
    assert cs2 in courses
    assert cs3 in courses


def test_remove_course(populated_catalog):
    """Verify successful removal of an existing course."""
    assert populated_catalog.remove_course("MCS-101")
    assert not populated_catalog.contains_course("MCS-101")
    assert len(populated_catalog.get_all_courses()) == 2


def test_remove_missing_course(catalog):
    """Verify that removing a missing course returns False."""
    assert not catalog.remove_course("MCS-999")


def test_get_courses_by_semester(populated_catalog, cs1, cs2, cs3):
    """Verify filtering based on semester availability."""
    fall_courses = populated_catalog.get_courses_by_semester("Fall")
    spring_courses = populated_catalog.get_courses_by_semester("Spring")
    summer_courses = populated_catalog.get_courses_by_semester("Summer")

    assert fall_courses == [cs1, cs3]
    assert spring_courses == [cs1, cs2]
    assert summer_courses == []


def test_get_courses_by_requirement(populated_catalog):
    """Verify filtering based on academic requirements."""
    cs_courses = populated_catalog.get_courses_by_requirement(
        "Computer Science"
    )

    assert len(cs_courses) == 3
    assert populated_catalog.get_courses_by_requirement("Music") == []


def test_eligible_courses_no_prerequisites(populated_catalog, cs1):
    """Verify eligibility for a student with no completed courses."""
    eligible = populated_catalog.get_eligible_courses(set(), "Fall")

    assert eligible == [cs1]


def test_eligible_courses_completed_prerequisites(populated_catalog, cs2):
    """Verify eligibility after completing a prerequisite."""
    eligible = populated_catalog.get_eligible_courses(
        {"MCS-101"}, "Spring"
    )

    assert eligible == [cs2]


def test_eligible_courses_multiple_prerequisites(
    populated_catalog, cs3
):
    """Verify eligibility when multiple prerequisites are required."""
    eligible = populated_catalog.get_eligible_courses(
        {"MCS-101", "MCS-102", "MCS-201"}, "Fall"
    )

    assert eligible == [cs3]


def test_eligible_courses_missing_prerequisites(
    populated_catalog, cs3
):
    """Verify that missing prerequisites prevent eligibility."""
    eligible = populated_catalog.get_eligible_courses(
        {"MCS-101", "MCS-102"}, "Fall"
    )

    assert cs3 not in eligible


def test_eligible_courses_already_completed(populated_catalog):
    """Verify that completed courses are excluded from eligibility."""
    eligible = populated_catalog.get_eligible_courses(
        {"MCS-101", "MCS-102", "MCS-201", "MCS-301"}, "Fall"
    )

    assert eligible == []


def test_eligible_courses_wrong_semester(populated_catalog):
    """Verify that unavailable courses are excluded from eligibility."""
    eligible = populated_catalog.get_eligible_courses(
        {"MCS-101"}, "Fall"
    )

    assert eligible == []