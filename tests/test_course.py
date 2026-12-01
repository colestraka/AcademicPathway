import pytest
from models.course import Course

@pytest.fixture
def cs1():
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
    return Course(
        course_id="MCS-301",
        name="Algorithms",
        credits=4.0,
        prerequisites=["MCS-102", "MCS-201"],
        requirements=["Computer Science"],
        offered_semesters=["Fall"]
    )


def test_course_creation(cs1):
    assert cs1.course_id == "MCS-101"
    assert cs1.name == "Computer Science I"
    assert cs1.credits == 4.0
    assert cs1.prerequisites == []
    assert cs1.requirements == ["Computer Science"]
    assert cs1.offered_semesters == ["Fall", "Spring"]

def test_is_offered(cs2):
    assert cs2.is_offered("Spring")
    assert not cs2.is_offered("Fall")
    assert not cs2.is_offered("Summer")

def test_has_prerequisites(cs1, cs2):

    assert not cs1.has_prerequisites()
    assert cs2.has_prerequisites()


def test_prerequisites_met(cs2):

    assert not cs2.prerequisites_met(set())
    assert cs2.prerequisites_met({"MCS-101"})
    assert not cs2.prerequisites_met({"MCS-150"})
    assert cs2.prerequisites_met({"MCS-101", "MCS-150"})


def test_multiple_prerequisites(cs3):

    assert not cs3.prerequisites_met(set())
    assert not cs3.prerequisites_met({"MCS-102"})
    assert not cs3.prerequisites_met({"MCS-201"})
    assert cs3.prerequisites_met({"MCS-102", "MCS-201"})
    assert cs3.prerequisites_met({"MCS-102", "MCS-201", "MCS-101"})


def test_no_prerequisites(cs1):

    assert cs1.prerequisites_met(set())
    assert cs1.prerequisites_met({"MCS-150"})