"""Unit tests for prerequisite graph construction and traversal."""

import pytest

from algorithms.prerequisite_graph import PrerequisiteGraph
from models.course_catalog import CourseCatalog
from models.course import Course


@pytest.fixture
def complete_catalog(cs1, cs2, cs3, discrete_math):
    """Provide a catalog containing all prerequisite courses."""
    catalog = CourseCatalog()

    catalog.add_course(cs1)
    catalog.add_course(cs2)
    catalog.add_course(cs3)
    catalog.add_course(discrete_math)

    return catalog


@pytest.fixture
def graph(complete_catalog):
    """Provide a prerequisite graph for testing."""
    return PrerequisiteGraph(complete_catalog)

def test_direct_dependents(graph):
    """Verify retrieval of directly dependent courses."""
    assert graph.get_direct_dependents("MCS-101") == {"MCS-102"}
    assert graph.get_direct_dependents("MCS-102") == {"MCS-301"}
    assert graph.get_direct_dependents("MCS-201") == {"MCS-301"}


def test_no_direct_dependents(graph):
    """Verify that a course without dependents returns an empty set."""
    assert graph.get_direct_dependents("MCS-301") == set()


def test_direct_prerequisites(graph):
    """Verify retrieval of direct prerequisites."""
    assert graph.get_direct_prerequisites("MCS-102") == {"MCS-101"}

    assert graph.get_direct_prerequisites("MCS-301") == {
        "MCS-102", "MCS-201"
    }


def test_no_direct_prerequisites(graph):
    """Verify that courses without prerequisites return empty sets."""
    assert graph.get_direct_prerequisites("MCS-101") == set()
    assert graph.get_direct_prerequisites("MCS-201") == set()

def test_all_prerequisites(graph):
    """Verify retrieval of direct and indirect prerequisites."""
    assert graph.get_all_prerequisites("MCS-301") == {
        "MCS-101", "MCS-102", "MCS-201"
    }


def test_all_prerequisites_single_dependency(graph):
    """Verify traversal of a single prerequisite relationship."""
    assert graph.get_all_prerequisites("MCS-102") == {"MCS-101"}


def test_all_prerequisites_empty(graph):
    """Verify traversal of courses without prerequisites."""
    assert graph.get_all_prerequisites("MCS-101") == set()


def test_excludes_original_course(graph):
    """Verify that a course is excluded from its prerequisite set."""
    assert "MCS-301" not in graph.get_all_prerequisites("MCS-301")

def test_shared_prerequisites():
    """Verify traversal when multiple branches share a prerequisite."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, [], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("D", "Course D", 4.0, ["B", "C"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.get_all_prerequisites("D") == {"A", "B", "C"}

def test_missing_prerequisite(cs2):
    """Verify that missing prerequisite courses are rejected."""
    catalog = CourseCatalog()
    catalog.add_course(cs2)

    with pytest.raises(ValueError):
        PrerequisiteGraph(catalog)


def test_unknown_course_dependents(graph):
    """Verify rejection of unknown course IDs."""
    with pytest.raises(ValueError):
        graph.get_direct_dependents("MCS-999")


def test_unknown_course_prerequisites(graph):
    """Verify rejection of unknown course IDs."""
    with pytest.raises(ValueError):
        graph.get_direct_prerequisites("MCS-999")


def test_unknown_course_all_prerequisites(graph):
    """Verify rejection of unknown course IDs during traversal."""
    with pytest.raises(ValueError):
        graph.get_all_prerequisites("MCS-999")

def test_dependents_encapsulation(graph):
    """Verify that returned sets cannot modify the internal graph."""
    dependents = graph.get_direct_dependents("MCS-101")
    dependents.clear()

    assert graph.get_direct_dependents("MCS-101") == {"MCS-102"}


def test_prerequisites_encapsulation(graph):
    """Verify that returned prerequisite sets are independent."""
    prerequisites = graph.get_direct_prerequisites("MCS-301")
    prerequisites.clear()

    assert graph.get_direct_prerequisites("MCS-301") == {
        "MCS-102", "MCS-201"
    }

def test_no_cycle(graph):
    """Verify that a valid prerequisite graph contains no cycles."""
    assert graph.has_cycle() is False


def test_empty_graph_no_cycle():
    """Verify that an empty graph contains no cycles."""
    catalog = CourseCatalog()
    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is False

def test_self_dependency():
    """Verify detection of a course that requires itself."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, ["A"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is True

def test_two_course_cycle():
    """Verify detection of two mutually dependent courses."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, ["B"], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is True

def test_three_course_cycle():
    """Verify detection of a cycle involving three courses."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, ["C"], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["B"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is True

def test_shared_dependencies_no_cycle():
    """Verify that shared dependencies are not mistaken for cycles."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, [], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("D", "Course D", 4.0, ["B", "C"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is False

def test_disconnected_graph_with_cycle():
    """Verify detection of cycles in disconnected components."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, [], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["D"], [], ["Fall"])
    )
    catalog.add_course(
        Course("D", "Course D", 4.0, ["C"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.has_cycle() is True

def test_topological_sort_all_courses(graph):
    """Verify that every course appears exactly once."""
    ordering = graph.topological_sort()

    assert len(ordering) == 4

    assert set(ordering) == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }

def test_topological_sort_prerequisite_order(graph):
    """Verify that prerequisites appear before dependent courses."""
    ordering = graph.topological_sort()

    assert ordering.index("MCS-101") < ordering.index("MCS-102")
    assert ordering.index("MCS-102") < ordering.index("MCS-301")
    assert ordering.index("MCS-201") < ordering.index("MCS-301")

def test_topological_sort_empty_graph():
    """Verify that an empty graph produces an empty ordering."""
    catalog = CourseCatalog()
    graph = PrerequisiteGraph(catalog)

    assert graph.topological_sort() == []

def test_topological_sort_single_course(cs1):
    """Verify topological sorting of a single course."""
    catalog = CourseCatalog()
    catalog.add_course(cs1)

    graph = PrerequisiteGraph(catalog)

    assert graph.topological_sort() == ["MCS-101"]

def test_topological_sort_linear_chain():
    """Verify ordering of a linear prerequisite chain."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, [], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["B"], [], ["Fall"])
    )
    catalog.add_course(
        Course("D", "Course D", 4.0, ["C"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    assert graph.topological_sort() == ["A", "B", "C", "D"]

def test_topological_sort_cycle():
    """Verify that circular dependencies raise an exception."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, ["B"], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    with pytest.raises(ValueError):
        graph.topological_sort()

def test_topological_sort_disconnected_cycle():
    """Verify that a partially sortable graph raises an exception."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course("A", "Course A", 4.0, [], [], ["Fall"])
    )
    catalog.add_course(
        Course("B", "Course B", 4.0, ["A"], [], ["Fall"])
    )
    catalog.add_course(
        Course("C", "Course C", 4.0, ["D"], [], ["Fall"])
    )
    catalog.add_course(
        Course("D", "Course D", 4.0, ["C"], [], ["Fall"])
    )

    graph = PrerequisiteGraph(catalog)

    with pytest.raises(ValueError):
        graph.topological_sort()

def test_topological_sort_preserves_graph(graph):
    """Verify that topological sorting does not modify the graph."""
    graph.topological_sort()

    assert graph.get_direct_prerequisites("MCS-301") == {
        "MCS-102", "MCS-201"
    }

    assert graph.get_direct_dependents("MCS-101") == {
        "MCS-102"
    }

    assert graph.has_cycle() is False

    assert len(graph.topological_sort()) == 4