"""Tests for immutable academic plan search states."""

from dataclasses import FrozenInstanceError

import pytest

from models.search_state import SearchState


@pytest.fixture
def initial_state():
    """Create an initial search state with one completed course."""
    return SearchState(
        semester_index=0,
        completed_courses=frozenset({"CS-101"})
    )

# Initialization tests

def test_initial_state(initial_state):
    """Verify initial search state attributes."""
    assert initial_state.semester_index == 0
    assert initial_state.completed_courses == frozenset({"CS-101"})
    assert initial_state.scheduled_semesters == ()


def test_empty_state():
    """Verify construction without completed courses."""
    state = SearchState(
        semester_index=0,
        completed_courses=frozenset()
    )

    assert state.semester_index == 0
    assert not state.completed_courses
    assert not state.scheduled_semesters


def test_state_with_scheduling_history():
    """Verify construction with previously scheduled semesters."""
    state = SearchState(
        semester_index=2,
        completed_courses=frozenset({
            "CS-101", "CS-102", "MATH-101"
        }),
        scheduled_semesters=(
            frozenset({"CS-102"}),
            frozenset({"MATH-101"})
        )
    )

    assert state.semester_index == 2
    assert len(state.completed_courses) == 3
    assert len(state.scheduled_semesters) == 2


def test_state_with_empty_semester():
    """Verify that empty semesters are supported."""
    state = SearchState(
        semester_index=1,
        completed_courses=frozenset({"CS-101"}),
        scheduled_semesters=(frozenset(),)
    )

    assert state.semester_index == 1
    assert state.scheduled_semesters == (frozenset(),)

# Structural validation tests

@pytest.mark.parametrize(
    "index",
    [None, True, False, 1.5, "1", [], {}]
)
def test_invalid_semester_index_type(index):
    """Verify rejection of noninteger semester indices."""
    with pytest.raises(TypeError):
        SearchState(index, frozenset())


@pytest.mark.parametrize("index", [-1, -5, -100])
def test_negative_semester_index(index):
    """Verify rejection of negative semester indices."""
    with pytest.raises(ValueError):
        SearchState(index, frozenset())


@pytest.mark.parametrize(
    "completed",
    [None, [], {}, {"CS-101"}, "CS-101", 1]
)
def test_invalid_completed_courses_type(completed):
    """Verify that completed courses must be a frozenset."""
    with pytest.raises(TypeError):
        SearchState(0, completed)


@pytest.mark.parametrize(
    "history",
    [None, [], {}, set(), "CS-101", 1]
)
def test_invalid_scheduling_history_type(history):
    """Verify that scheduling history must be a tuple."""
    with pytest.raises(TypeError):
        SearchState(0, frozenset(), history)


@pytest.mark.parametrize(
    "semester",
    [None, [], {}, {"CS-101"}, "CS-101", 1]
)
def test_invalid_scheduled_semester_type(semester):
    """Verify that each semester must be a frozenset."""
    with pytest.raises(TypeError):
        SearchState(
            1,
            frozenset({"CS-101"}),
            (semester,)
        )


@pytest.mark.parametrize(
    "index, history",
    [
        (1, ()),
        (2, (frozenset(),)),
        (0, (frozenset(),)),
        (3, (frozenset(), frozenset()))
    ]
)
def test_inconsistent_semester_index(index, history):
    """Verify that the index matches the history length."""
    with pytest.raises(ValueError, match="scheduling history"):
        SearchState(index, frozenset(), history)

# Course ID validation tests

@pytest.mark.parametrize(
    "course_id",
    [None, 1, 1.5, True, ("CS-101",)]
)
def test_nonstring_completed_course_id(course_id):
    """Verify rejection of nonstring completed course IDs."""
    with pytest.raises(TypeError, match="Course IDs"):
        SearchState(
            0,
            frozenset({course_id})
        )


@pytest.mark.parametrize(
    "course_id",
    ["", " ", "\t", "\n", "   "]
)
def test_empty_completed_course_id(course_id):
    """Verify rejection of empty course IDs."""
    with pytest.raises(ValueError, match="cannot be empty"):
        SearchState(
            0,
            frozenset({course_id})
        )


@pytest.mark.parametrize(
    "course_id",
    [" CS-101", "CS-101 ", " CS-101 ", "\tCS-101"]
)
def test_completed_course_id_whitespace(course_id):
    """Verify rejection of surrounding whitespace."""
    with pytest.raises(ValueError, match="whitespace"):
        SearchState(
            0,
            frozenset({course_id})
        )


@pytest.mark.parametrize(
    "course_id",
    [None, 1, True]
)
def test_nonstring_scheduled_course_id(course_id):
    """Verify validation of scheduled course ID types."""
    with pytest.raises(TypeError, match="Course IDs"):
        SearchState(
            1,
            frozenset(),
            (frozenset({course_id}),)
        )


@pytest.mark.parametrize(
    "course_id",
    ["", " ", " CS-101", "CS-101 "]
)
def test_invalid_scheduled_course_id(course_id):
    """Verify validation of malformed scheduled course IDs."""
    with pytest.raises(ValueError):
        SearchState(
            1,
            frozenset(),
            (frozenset({course_id}),)
        )

# Scheduling history consistency tests

def test_duplicate_scheduled_course():
    """Verify rejection of courses scheduled multiple times."""
    with pytest.raises(ValueError, match="multiple times"):
        SearchState(
            2,
            frozenset({"CS-101"}),
            (
                frozenset({"CS-101"}),
                frozenset({"CS-101"})
            )
        )


def test_duplicate_course_nonconsecutive_semesters():
    """Verify duplicate detection across separated semesters."""
    with pytest.raises(ValueError, match="multiple times"):
        SearchState(
            3,
            frozenset({"CS-101", "CS-102"}),
            (
                frozenset({"CS-101"}),
                frozenset({"CS-102"}),
                frozenset({"CS-101"})
            )
        )


def test_scheduled_course_missing_from_completed():
    """Verify that scheduled courses must appear in completed courses."""
    with pytest.raises(ValueError, match="missing from completed"):
        SearchState(
            1,
            frozenset({"CS-101"}),
            (frozenset({"CS-102"}),)
        )


def test_multiple_missing_scheduled_courses():
    """Verify detection of multiple missing scheduled courses."""
    with pytest.raises(ValueError, match="missing from completed"):
        SearchState(
            2,
            frozenset(),
            (
                frozenset({"CS-101"}),
                frozenset({"CS-102"})
            )
        )


def test_completed_courses_outside_history():
    """Verify support for courses completed before planning began."""
    state = SearchState(
        1,
        frozenset({"CS-101", "CS-102"}),
        (frozenset({"CS-102"}),)
    )

    assert "CS-101" in state.completed_courses
    assert "CS-101" not in state.scheduled_semesters[0]

# State transition tests

def test_advance_single_course(initial_state):
    """Verify advancement with one selected course."""
    result = initial_state.advance(
        frozenset({"CS-102"})
    )

    assert result.semester_index == 1
    assert result.completed_courses == frozenset({
        "CS-101", "CS-102"
    })
    assert result.scheduled_semesters == (
        frozenset({"CS-102"}),
    )


def test_advance_multiple_courses(initial_state):
    """Verify advancement with multiple selected courses."""
    selected = frozenset({
        "CS-102", "MATH-101", "REL-101"
    })

    result = initial_state.advance(selected)

    assert result.semester_index == 1
    assert result.completed_courses == (
        initial_state.completed_courses | selected
    )
    assert result.scheduled_semesters == (selected,)


def test_advance_empty_semester(initial_state):
    """Verify advancement without selecting courses."""
    result = initial_state.advance(frozenset())

    assert result.semester_index == 1
    assert result.completed_courses == initial_state.completed_courses
    assert result.scheduled_semesters == (frozenset(),)


def test_advance_multiple_semesters(initial_state):
    """Verify consecutive state transitions."""
    first = initial_state.advance(
        frozenset({"CS-102"})
    )

    second = first.advance(
        frozenset({"CS-201"})
    )

    third = second.advance(
        frozenset({"CS-301"})
    )

    assert third.semester_index == 3

    assert third.completed_courses == frozenset({
        "CS-101", "CS-102", "CS-201", "CS-301"
    })

    assert third.scheduled_semesters == (
        frozenset({"CS-102"}),
        frozenset({"CS-201"}),
        frozenset({"CS-301"})
    )


def test_advance_returns_new_state(initial_state):
    """Verify that advancement creates a separate object."""
    result = initial_state.advance(frozenset())

    assert isinstance(result, SearchState)
    assert result is not initial_state


def test_advance_already_completed_course(initial_state):
    """Verify rejection of previously completed courses."""
    with pytest.raises(ValueError, match="already been completed"):
        initial_state.advance(
            frozenset({"CS-101"})
        )


def test_advance_mixed_duplicate_courses(initial_state):
    """Verify rejection when only some selected courses are duplicates."""
    with pytest.raises(ValueError, match="already been completed"):
        initial_state.advance(
            frozenset({"CS-101", "CS-102"})
        )


def test_advance_previously_scheduled_course(initial_state):
    """Verify rejection of courses scheduled in earlier states."""
    next_state = initial_state.advance(
        frozenset({"CS-102"})
    )

    with pytest.raises(ValueError, match="already been completed"):
        next_state.advance(
            frozenset({"CS-102"})
        )


@pytest.mark.parametrize(
    "selected",
    [None, [], {}, {"CS-102"}, "CS-102", 1]
)
def test_advance_invalid_collection(initial_state, selected):
    """Verify that selected courses must be a frozenset."""
    with pytest.raises(TypeError):
        initial_state.advance(selected)


@pytest.mark.parametrize(
    "course_id",
    [None, 1, True]
)
def test_advance_nonstring_course_id(initial_state, course_id):
    """Verify rejection of nonstring selected course IDs."""
    with pytest.raises(TypeError):
        initial_state.advance(
            frozenset({course_id})
        )


@pytest.mark.parametrize(
    "course_id",
    ["", " ", " CS-102", "CS-102 "]
)
def test_advance_invalid_course_id(initial_state, course_id):
    """Verify rejection of malformed selected course IDs."""
    with pytest.raises(ValueError):
        initial_state.advance(
            frozenset({course_id})
        )

# Immutability and branch independence tests

@pytest.mark.parametrize(
    "attribute, value",
    [
        ("semester_index", 5),
        ("completed_courses", frozenset()),
        ("scheduled_semesters", (frozenset(),))
    ]
)
def test_state_attributes_are_immutable(
    initial_state,
    attribute,
    value
):
    """Verify that frozen state attributes cannot be reassigned."""
    with pytest.raises(FrozenInstanceError):
        setattr(initial_state, attribute, value)


def test_completed_courses_are_immutable(initial_state):
    """Verify that completed courses cannot be modified in place."""
    with pytest.raises(AttributeError):
        initial_state.completed_courses.add("CS-102")


def test_scheduling_history_is_immutable(initial_state):
    """Verify that scheduling history cannot be modified in place."""
    with pytest.raises(AttributeError):
        initial_state.scheduled_semesters.append(frozenset())


def test_scheduled_semester_is_immutable(initial_state):
    """Verify that individual semester selections are immutable."""
    result = initial_state.advance(
        frozenset({"CS-102"})
    )

    with pytest.raises(AttributeError):
        result.scheduled_semesters[0].add("CS-201")


def test_advance_preserves_original_state(initial_state):
    """Verify that advancement leaves the original state unchanged."""
    initial_state.advance(
        frozenset({"CS-102"})
    )

    assert initial_state.semester_index == 0
    assert initial_state.completed_courses == frozenset({"CS-101"})
    assert initial_state.scheduled_semesters == ()


def test_independent_search_branches(initial_state):
    """Verify that branches do not share mutable state."""
    branch_a = initial_state.advance(
        frozenset({"CS-102"})
    )

    branch_b = initial_state.advance(
        frozenset({"MATH-101"})
    )

    assert "CS-102" in branch_a.completed_courses
    assert "CS-102" not in branch_b.completed_courses

    assert "MATH-101" in branch_b.completed_courses
    assert "MATH-101" not in branch_a.completed_courses


def test_nested_branch_independence(initial_state):
    """Verify independence across multiple levels of search."""
    parent = initial_state.advance(
        frozenset({"CS-102"})
    )

    branch_a = parent.advance(
        frozenset({"CS-201"})
    )

    branch_b = parent.advance(
        frozenset({"REL-101"})
    )

    assert "CS-201" not in branch_b.completed_courses
    assert "REL-101" not in branch_a.completed_courses

    assert parent.semester_index == 1
    assert len(parent.completed_courses) == 2

    assert branch_a.semester_index == 2
    assert branch_b.semester_index == 2

# Equality and hashing tests

def test_equal_states():
    """Verify equality between independently constructed states."""
    first = SearchState(
        0,
        frozenset({"CS-101"})
    )

    second = SearchState(
        0,
        frozenset({"CS-101"})
    )

    assert first == second


def test_equal_states_have_equal_hashes():
    """Verify consistent hashing for equivalent states."""
    first = SearchState(
        0,
        frozenset({"CS-101"})
    )

    second = SearchState(
        0,
        frozenset({"CS-101"})
    )

    assert hash(first) == hash(second)


def test_different_completed_courses():
    """Verify inequality when completed courses differ."""
    first = SearchState(
        0,
        frozenset({"CS-101"})
    )

    second = SearchState(
        0,
        frozenset({"CS-102"})
    )

    assert first != second


def test_different_semester_indices(initial_state):
    """Verify inequality when planning positions differ."""
    next_state = initial_state.advance(frozenset())

    assert initial_state != next_state


def test_same_completed_courses_different_history():
    """Verify that different scheduling histories remain distinct."""
    completed = frozenset({"A", "B", "C"})

    first = SearchState(
        2,
        completed,
        (
            frozenset({"A", "B"}),
            frozenset({"C"})
        )
    )

    second = SearchState(
        2,
        completed,
        (
            frozenset({"A"}),
            frozenset({"B", "C"})
        )
    )

    assert first != second
    assert len({first, second}) == 2


def test_course_selection_order_does_not_affect_equality():
    """Verify that course ordering within a semester is irrelevant."""
    first = SearchState(
        1,
        frozenset({"A", "B"}),
        (frozenset(["A", "B"]),)
    )

    second = SearchState(
        1,
        frozenset({"B", "A"}),
        (frozenset(["B", "A"]),)
    )

    assert first == second
    assert hash(first) == hash(second)


def test_state_as_dictionary_key(initial_state):
    """Verify that search states can be dictionary keys."""
    cache = {initial_state: 0.5}

    equivalent_state = SearchState(
        0,
        frozenset({"CS-101"})
    )

    assert cache[equivalent_state] == 0.5


def test_state_set_membership(initial_state):
    """Verify that equivalent states are recognized in sets."""
    visited = {initial_state}

    equivalent_state = SearchState(
        0,
        frozenset({"CS-101"})
    )

    assert equivalent_state in visited


def test_duplicate_states_in_set(initial_state):
    """Verify that equivalent states are deduplicated."""
    equivalent_state = SearchState(
        0,
        frozenset({"CS-101"})
    )

    visited = {initial_state, equivalent_state}

    assert len(visited) == 1