"""Tests for academic plan optimization and combinatorial search."""

from itertools import combinations

import pytest

from algorithms.plan_optimizer import PlanOptimizer
from algorithms.plan_generator import PlanGenerator
from algorithms.plan_scorer import PlanScorer
from algorithms.plan_validator import PlanValidator
from algorithms.prerequisite_graph import PrerequisiteGraph
from models.course import Course
from models.course_catalog import CourseCatalog
from models.academic_plan import AcademicPlan
from models.search_state import SearchState
from models.student import Student
from models.plan_score import PlanScore
from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)
from models.optimization_preferences import OptimizationPreferences
from models.optimization_result import OptimizationResult

@pytest.fixture
def optimizer(requirement_catalog):
    """Create an optimizer using the shared course catalog."""
    return PlanOptimizer(requirement_catalog)


def create_test_course(
    course_id: str,
    credits: float,
    prerequisites: list[str] | None = None
) -> Course:
    """Create a course for optimizer testing.

    Args:
        course_id: Unique course identifier.
        credits: Number of credits assigned to the course.
        prerequisites: Optional prerequisite course IDs.

    Returns:
        A Course object configured for testing.
    """
    return Course(
        course_id=course_id,
        name=f"Test Course {course_id}",
        credits=credits,
        prerequisites=(
            prerequisites.copy()
            if prerequisites is not None
            else []
        ),
        requirements=[],
        offered_semesters=["Spring", "Fall"]
    )


@pytest.fixture
def combination_courses():
    """Create courses with different credit values."""
    return [
        create_test_course("A", 4),
        create_test_course("B", 2),
        create_test_course("C", 4)
    ]

# Constructor tests

def test_optimizer_initialization(
    optimizer,
    requirement_catalog
):
    """Verify that the optimizer initializes its dependencies."""
    assert optimizer.catalog is requirement_catalog
    assert isinstance(optimizer.graph, PrerequisiteGraph)
    assert isinstance(optimizer.validator, PlanValidator)
    assert isinstance(optimizer.scorer, PlanScorer)
    assert isinstance(optimizer.generator, PlanGenerator)


def test_optimizer_empty_catalog():
    """Verify initialization with an empty catalog."""
    catalog = CourseCatalog()
    optimizer = PlanOptimizer(catalog)

    assert optimizer.catalog is catalog
    assert not optimizer.graph.has_cycle()


@pytest.mark.parametrize(
    "catalog",
    [None, [], {}, "invalid", 1, True]
)
def test_optimizer_invalid_catalog(catalog):
    """Verify rejection of invalid catalog objects."""
    with pytest.raises(TypeError, match="CourseCatalog"):
        PlanOptimizer(catalog)


def test_optimizer_cyclic_prerequisites():
    """Verify rejection of cyclic prerequisite relationships."""
    catalog = CourseCatalog()

    catalog.add_course(
        create_test_course("A", 4, ["B"])
    )

    catalog.add_course(
        create_test_course("B", 4, ["A"])
    )

    with pytest.raises(ValueError, match="cycle"):
        PlanOptimizer(catalog)


def test_optimizer_missing_prerequisite():
    """Verify rejection of missing prerequisite courses."""
    catalog = CourseCatalog()

    catalog.add_course(
        create_test_course("A", 4, ["MISSING"])
    )

    with pytest.raises(ValueError, match="missing prerequisite"):
        PlanOptimizer(catalog)


def test_optimizer_self_referencing_prerequisite():
    """Verify rejection of a course requiring itself."""
    catalog = CourseCatalog()

    catalog.add_course(
        create_test_course("A", 4, ["A"])
    )

    with pytest.raises(ValueError, match="cycle"):
        PlanOptimizer(catalog)

# Basic combination generation tests

def test_generate_semester_combinations_basic(
    optimizer,
    combination_courses
):
    """Verify generation of expected valid combinations."""
    result = optimizer._generate_semester_combinations(
        combination_courses,
        4,
        6
    )

    expected = {
        frozenset({"A", "B"}),
        frozenset({"A"}),
        frozenset({"B", "C"}),
        frozenset({"C"})
    }

    assert set(result) == expected
    assert len(result) == 4


@pytest.mark.parametrize(
    "minimum, maximum, expected_count",
    [
        (0, 10, 8),
        (0, 6, 6),
        (2, 2, 1),
        (4, 4, 2),
        (6, 6, 2),
        (8, 8, 1),
        (10, 10, 1),
        (11, 15, 0),
        (4, 6, 4),
        (0, 1, 1)
    ]
)
def test_generate_semester_combination_counts(
    optimizer,
    combination_courses,
    minimum,
    maximum,
    expected_count
):
    """Verify combination counts under different credit limits."""
    result = optimizer._generate_semester_combinations(
        combination_courses,
        minimum,
        maximum
    )

    assert len(result) == expected_count


def test_generate_semester_combination_types(
    optimizer,
    combination_courses
):
    """Verify that results contain immutable course selections."""
    result = optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    assert isinstance(result, list)

    assert all(
        isinstance(selection, frozenset)
        for selection in result
    )


def test_generate_semester_combinations_no_duplicates(
    optimizer,
    combination_courses
):
    """Verify that each combination is generated only once."""
    result = optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    assert len(result) == len(set(result))

# Combination edge case tests

def test_combinations_empty_courses_zero_minimum(optimizer):
    """Verify that an empty semester is allowed."""
    result = optimizer._generate_semester_combinations(
        [],
        0,
        18
    )

    assert result == [frozenset()]


def test_combinations_empty_courses_positive_minimum(optimizer):
    """Verify that an empty semester cannot meet positive credits."""
    result = optimizer._generate_semester_combinations(
        [],
        4,
        18
    )

    assert result == []


@pytest.mark.parametrize(
    "minimum, maximum, expected_count",
    [
        (0, 4, 2),
        (4, 4, 1),
        (0, 3, 1),
        (5, 10, 0)
    ]
)
def test_combinations_single_course(
    optimizer,
    minimum,
    maximum,
    expected_count
):
    """Verify combinations containing one eligible course."""
    courses = [create_test_course("A", 4)]

    result = optimizer._generate_semester_combinations(
        courses,
        minimum,
        maximum
    )

    assert len(result) == expected_count


def test_combinations_zero_credit_courses(optimizer):
    """Verify support for zero-credit courses."""
    courses = [
        create_test_course("A", 0),
        create_test_course("B", 0)
    ]

    result = optimizer._generate_semester_combinations(
        courses,
        0,
        4
    )

    assert len(result) == 4


def test_combinations_mixed_zero_credit_courses(optimizer):
    """Verify combinations with zero and positive credit courses."""
    courses = [
        create_test_course("A", 0),
        create_test_course("B", 4)
    ]

    result = optimizer._generate_semester_combinations(
        courses,
        4,
        4
    )

    assert set(result) == {
        frozenset({"B"}),
        frozenset({"A", "B"})
    }


def test_combinations_fractional_credits(optimizer):
    """Verify support for fractional course credits."""
    courses = [
        create_test_course("A", 0.5),
        create_test_course("B", 1.5),
        create_test_course("C", 2.0)
    ]

    result = optimizer._generate_semester_combinations(
        courses,
        2,
        2
    )

    assert set(result) == {
        frozenset({"A", "B"}),
        frozenset({"C"})
    }


def test_combinations_course_exceeds_maximum(optimizer):
    """Verify that oversized courses are excluded."""
    courses = [
        create_test_course("A", 20),
        create_test_course("B", 4)
    ]

    result = optimizer._generate_semester_combinations(
        courses,
        4,
        18
    )

    assert result == [frozenset({"B"})]


def test_combinations_insufficient_total_credits(optimizer):
    """Verify pruning when minimum credits are unreachable."""
    courses = [
        create_test_course("A", 2),
        create_test_course("B", 2)
    ]

    result = optimizer._generate_semester_combinations(
        courses,
        12,
        18
    )

    assert result == []

# Combination input validation tests

@pytest.mark.parametrize(
    "minimum",
    [-1, -10, float("inf"), float("-inf"), float("nan")]
)
def test_combinations_invalid_minimum(
    optimizer,
    combination_courses,
    minimum
):
    """Verify rejection of invalid minimum credit limits."""
    with pytest.raises(ValueError, match="Minimum credits"):
        optimizer._generate_semester_combinations(
            combination_courses,
            minimum,
            18
        )


@pytest.mark.parametrize(
    "maximum",
    [0, -1, -18, float("inf"), float("-inf"), float("nan")]
)
def test_combinations_invalid_maximum(
    optimizer,
    combination_courses,
    maximum
):
    """Verify rejection of invalid maximum credit limits."""
    with pytest.raises(ValueError, match="Maximum credits"):
        optimizer._generate_semester_combinations(
            combination_courses,
            0,
            maximum
        )


def test_combinations_minimum_exceeds_maximum(
    optimizer,
    combination_courses
):
    """Verify rejection of inconsistent credit limits."""
    with pytest.raises(ValueError, match="cannot exceed"):
        optimizer._generate_semester_combinations(
            combination_courses,
            18,
            12
        )


@pytest.mark.parametrize(
    "course",
    [None, "A", 1, {}, [], True]
)
def test_combinations_invalid_course_object(
    optimizer,
    course
):
    """Verify rejection of non-Course objects."""
    with pytest.raises(TypeError, match="Course objects"):
        optimizer._generate_semester_combinations(
            [course],
            0,
            18
        )


@pytest.mark.parametrize(
    "credits",
    [-1, -4, float("inf"), float("-inf"), float("nan")]
)
def test_combinations_invalid_course_credits(
    optimizer,
    credits
):
    """Verify rejection of invalid course credit values."""
    courses = [create_test_course("A", credits)]

    with pytest.raises(ValueError, match="invalid credits"):
        optimizer._generate_semester_combinations(
            courses,
            0,
            18
        )


def test_combinations_duplicate_course_ids(optimizer):
    """Verify rejection of duplicate course identifiers."""
    courses = [
        create_test_course("A", 4),
        create_test_course("A", 2)
    ]

    with pytest.raises(ValueError, match="Duplicate course ID"):
        optimizer._generate_semester_combinations(
            courses,
            0,
            18
        )

def brute_force_combinations(
    courses: list[Course],
    min_credits: float,
    max_credits: float
) -> set[frozenset[str]]:
    """Generate valid combinations using exhaustive enumeration.

    This reference implementation independently verifies the
    optimizer's recursive pruning algorithm.

    Args:
        courses: Courses available for selection.
        min_credits: Minimum semester credit load.
        max_credits: Maximum semester credit load.

    Returns:
        Set of all valid course combinations.
    """
    results: set[frozenset[str]] = set()

    for size in range(len(courses) + 1):
        for selection in combinations(courses, size):
            total_credits = sum(
                course.credits
                for course in selection
            )

            if min_credits <= total_credits <= max_credits:
                results.add(
                    frozenset(
                        course.course_id
                        for course in selection
                    )
                )

    return results

# Reference implementation comparison tests

@pytest.mark.parametrize(
    "credits",
    [
        [],
        [4],
        [4, 2],
        [4, 2, 4],
        [1, 2, 3, 4, 5],
        [0, 0, 4, 4],
        [0.5, 1.5, 2, 4],
        [4, 4, 4, 4, 4, 4],
        [1, 2, 3, 4, 5, 6, 7, 8]
    ]
)
@pytest.mark.parametrize(
    "minimum, maximum",
    [
        (0, 4),
        (0, 18),
        (4, 8),
        (8, 12),
        (12, 18),
        (4, 4),
        (20, 30)
    ]
)
def test_combinations_against_brute_force(
    optimizer,
    credits,
    minimum,
    maximum
):
    """Verify recursive results against exhaustive enumeration."""
    courses = [
        create_test_course(f"COURSE-{index}", credit)
        for index, credit in enumerate(credits)
    ]

    actual = optimizer._generate_semester_combinations(
        courses,
        minimum,
        maximum
    )

    expected = brute_force_combinations(
        courses,
        minimum,
        maximum
    )

    assert set(actual) == expected

    # Set equality alone would not detect duplicate results.
    assert len(actual) == len(expected)

# Determinism and data integrity tests

def test_combinations_deterministic(
    optimizer,
    combination_courses
):
    """Verify that repeated calls produce identical results."""
    first = optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    second = optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    assert first == second


def test_combinations_input_order_independent(
    optimizer,
    combination_courses
):
    """Verify deterministic ordering regardless of input order."""
    first = optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    second = optimizer._generate_semester_combinations(
        list(reversed(combination_courses)),
        0,
        10
    )

    assert first == second


def test_combinations_preserve_input_list(
    optimizer,
    combination_courses
):
    """Verify that generation does not modify the input list."""
    courses = list(reversed(combination_courses))
    original = courses.copy()

    optimizer._generate_semester_combinations(
        courses,
        0,
        10
    )

    assert courses == original


def test_combinations_preserve_course_attributes(
    optimizer,
    combination_courses
):
    """Verify that generation preserves course IDs and credits."""
    original = [
        (course.course_id, course.credits)
        for course in combination_courses
    ]

    optimizer._generate_semester_combinations(
        combination_courses,
        0,
        10
    )

    current = [
        (course.course_id, course.credits)
        for course in combination_courses
    ]

    assert current == original

# Initial search state tests

def test_create_initial_state(optimizer, student):
    """Verify initialization using existing academic progress."""
    state = optimizer._create_initial_state(student)

    assert isinstance(state, SearchState)
    assert state.semester_index == 0
    assert state.completed_courses == frozenset(
        student.completed_courses
    )
    assert state.scheduled_semesters == ()


def test_create_initial_state_no_completed_courses(
    optimizer,
    planning_student
):
    """Verify initialization for a student without completed courses."""
    state = optimizer._create_initial_state(planning_student)

    assert state.completed_courses == frozenset()
    assert state.semester_index == 0
    assert state.scheduled_semesters == ()


def test_create_initial_state_immutable_courses(
    optimizer,
    student
):
    """Verify that completed courses are stored immutably."""
    state = optimizer._create_initial_state(student)

    assert isinstance(state.completed_courses, frozenset)


def test_create_initial_state_independent_of_student(
    optimizer,
    student
):
    """Verify that later student changes do not affect the state."""
    state = optimizer._create_initial_state(student)
    original_courses = state.completed_courses

    student.complete_course("MCS-301")

    assert state.completed_courses == original_courses
    assert "MCS-301" not in state.completed_courses


def test_create_initial_state_preserves_student(
    optimizer,
    student
):
    """Verify that state creation does not modify the student."""
    original_courses = student.completed_courses.copy()

    optimizer._create_initial_state(student)

    assert student.completed_courses == original_courses


def test_create_initial_state_independent_branches(
    optimizer,
    planning_student
):
    """Verify that advancing a state preserves the initial state."""
    initial = optimizer._create_initial_state(planning_student)

    advanced = initial.advance(
        frozenset({"MCS-101"})
    )

    assert initial.completed_courses == frozenset()
    assert initial.semester_index == 0
    assert advanced.completed_courses == frozenset({"MCS-101"})
    assert advanced.semester_index == 1


@pytest.mark.parametrize(
    "invalid_student",
    [None, [], {}, "student", 1, True]
)
def test_create_initial_state_invalid_student(
    optimizer,
    invalid_student
):
    """Verify rejection of invalid student objects."""
    with pytest.raises(TypeError, match="Student"):
        optimizer._create_initial_state(invalid_student)

# Eligible course retrieval tests

@pytest.mark.parametrize(
    "completed, semester, expected",
    [
        (
            set(),
            "Spring",
            {"MCS-101", "MCS-201"}
        ),
        (
            set(),
            "Fall",
            {"MCS-101", "MCS-201"}
        ),
        (
            {"MCS-101"},
            "Spring",
            {"MCS-102", "MCS-201"}
        ),
        (
            {"MCS-101"},
            "Fall",
            {"MCS-201"}
        ),
        (
            {"MCS-101", "MCS-102"},
            "Fall",
            {"MCS-201"}
        ),
        (
            {"MCS-101", "MCS-201"},
            "Spring",
            {"MCS-102"}
        ),
        (
            {"MCS-101", "MCS-201"},
            "Fall",
            set()
        ),
        (
            {"MCS-101", "MCS-102", "MCS-201"},
            "Fall",
            {"MCS-301"}
        ),
        (
            {"MCS-101", "MCS-102", "MCS-201"},
            "Spring",
            set()
        ),
        (
            {"MCS-101", "MCS-102", "MCS-201", "MCS-301"},
            "Fall",
            set()
        )
    ]
)
def test_get_eligible_courses(
    optimizer,
    completed,
    semester,
    expected
):
    """Verify eligibility under different academic conditions."""
    state = SearchState(
        semester_index=0,
        completed_courses=frozenset(completed)
    )

    result = optimizer._get_eligible_courses(
        state,
        semester
    )

    assert {course.course_id for course in result} == expected


@pytest.mark.parametrize(
    "semester",
    ["spring", "SPRING", " Spring ", "sPrInG"]
)
def test_get_eligible_courses_normalized_semester(
    optimizer,
    semester
):
    """Verify normalization of semester names."""
    state = SearchState(0, frozenset())

    result = optimizer._get_eligible_courses(
        state,
        semester
    )

    assert {course.course_id for course in result} == {
        "MCS-101",
        "MCS-201"
    }


@pytest.mark.parametrize(
    "semester",
    ["Summer", "Winter", "", "Autumn", "Invalid"]
)
def test_get_eligible_courses_invalid_semester(
    optimizer,
    semester
):
    """Verify rejection of unsupported semesters."""
    state = SearchState(0, frozenset())

    with pytest.raises(ValueError, match="Semester"):
        optimizer._get_eligible_courses(state, semester)


@pytest.mark.parametrize(
    "state",
    [None, [], {}, "state", 1, True]
)
def test_get_eligible_courses_invalid_state(
    optimizer,
    state
):
    """Verify rejection of invalid search states."""
    with pytest.raises(TypeError, match="SearchState"):
        optimizer._get_eligible_courses(state, "Spring")


def test_get_eligible_courses_returns_course_objects(optimizer):
    """Verify that eligibility returns actual Course objects."""
    state = SearchState(0, frozenset())

    result = optimizer._get_eligible_courses(
        state,
        "Spring"
    )

    assert isinstance(result, list)
    assert all(isinstance(course, Course) for course in result)


def test_get_eligible_courses_canonical_objects(optimizer):
    """Verify that returned courses originate from the catalog."""
    state = SearchState(0, frozenset())

    result = optimizer._get_eligible_courses(
        state,
        "Spring"
    )

    for course in result:
        assert course is optimizer.catalog.get_course(
            course.course_id
        )


def test_get_eligible_courses_preserves_state(optimizer):
    """Verify that eligibility retrieval preserves search state."""
    state = SearchState(
        0,
        frozenset({"MCS-101"})
    )

    optimizer._get_eligible_courses(state, "Spring")

    assert state.completed_courses == frozenset({"MCS-101"})
    assert state.semester_index == 0
    assert state.scheduled_semesters == ()


def test_get_eligible_courses_after_advancing(optimizer):
    """Verify that scheduling prerequisites unlocks later courses."""
    initial = SearchState(0, frozenset())

    advanced = initial.advance(
        frozenset({"MCS-101"})
    )

    result = optimizer._get_eligible_courses(
        advanced,
        "Spring"
    )

    assert {course.course_id for course in result} == {
        "MCS-102",
        "MCS-201"
    }

# Degree requirement satisfaction tests

@pytest.mark.parametrize(
    "completed, expected",
    [
        (set(), False),
        ({"MCS-101"}, False),
        ({"MCS-101", "MCS-102"}, False),
        (
            {"MCS-101", "MCS-102", "MCS-201"},
            False
        ),
        (
            {"MCS-101", "MCS-102", "MCS-201", "MCS-301"},
            True
        )
    ]
)
def test_are_requirements_satisfied(
    optimizer,
    planning_student,
    full_cs_program,
    completed,
    expected
):
    """Verify requirement satisfaction at different progress levels."""
    state = SearchState(
        0,
        frozenset(completed)
    )

    result = optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [full_cs_program]
    )

    assert result is expected


def test_requirements_satisfied_multiple_programs(
    optimizer,
    planning_student,
    degree_program,
    full_cs_program
):
    """Verify satisfaction of multiple degree programs."""
    state = SearchState(
        0,
        frozenset({
            "MCS-101",
            "MCS-102",
            "MCS-201",
            "MCS-301"
        })
    )

    assert optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [degree_program, full_cs_program]
    )


def test_requirements_one_program_unsatisfied(
    optimizer,
    planning_student,
    degree_program,
    full_cs_program
):
    """Verify rejection when one program remains incomplete."""
    state = SearchState(
        0,
        frozenset({
            "MCS-101",
            "MCS-102",
            "MCS-201"
        })
    )

    assert optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [degree_program]
    )

    assert not optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [degree_program, full_cs_program]
    )


def test_requirements_empty_program_list(
    optimizer,
    planning_student
):
    """Document the behavior of an empty program collection."""
    state = optimizer._create_initial_state(planning_student)

    assert optimizer._are_requirements_satisfied(
        state,
        planning_student,
        []
    )


def test_requirements_empty_degree_program(
    optimizer,
    planning_student,
    empty_program
):
    """Verify that an empty degree program is not satisfied."""
    state = optimizer._create_initial_state(planning_student)

    assert not optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [empty_program]
    )


def test_requirements_preserve_original_student(
    optimizer,
    planning_student,
    full_cs_program
):
    """Verify that projected progress does not modify the student."""
    original_courses = planning_student.completed_courses.copy()

    state = SearchState(
        0,
        frozenset({
            "MCS-101",
            "MCS-102",
            "MCS-201",
            "MCS-301"
        })
    )

    optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [full_cs_program]
    )

    assert planning_student.completed_courses == original_courses


def test_requirements_satisfied_after_advancing(
    optimizer,
    planning_student,
    full_cs_program
):
    """Verify requirement satisfaction after scheduling courses."""
    state = SearchState(0, frozenset())

    state = state.advance(
        frozenset({"MCS-101", "MCS-201"})
    )

    state = state.advance(
        frozenset({"MCS-102"})
    )

    assert not optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [full_cs_program]
    )

    state = state.advance(
        frozenset({"MCS-301"})
    )

    assert optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [full_cs_program]
    )

@pytest.fixture
def optimizer_semester_dates():
    """Create a chronological academic planning timeline."""
    return [
        (2027, "Fall"),
        (2028, "Spring"),
        (2028, "Fall"),
        (2029, "Spring")
    ]


@pytest.fixture
def completed_search_state():
    """Create a search state satisfying the full CS program."""
    state = SearchState(0, frozenset())

    state = state.advance(
        frozenset({"MCS-101", "MCS-201"})
    )

    state = state.advance(
        frozenset({"MCS-102"})
    )

    state = state.advance(
        frozenset({"MCS-301"})
    )

    return state

# Academic plan reconstruction tests

def test_build_academic_plan(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify reconstruction of an academic plan."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    assert isinstance(plan, AcademicPlan)
    assert plan.plan_id == "OPT-001"
    assert plan.student_id == planning_student.student_id
    assert plan.get_semester_count() == 3
    assert plan.get_total_credits() == 16


def test_build_academic_plan_course_ids(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify that every scheduled course is reconstructed."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    assert plan.get_all_course_ids() == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }


def test_build_academic_plan_semester_assignments(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify that courses are assigned to their correct semesters."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    expected = [
        {"MCS-101", "MCS-201"},
        {"MCS-102"},
        {"MCS-301"}
    ]

    for semester, course_ids in zip(
        plan.get_all_semesters(),
        expected
    ):
        assert {
            course.course_id
            for course in semester.get_all_courses()
        } == course_ids


def test_build_academic_plan_chronological_order(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify chronological reconstruction of semesters."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    actual = [
        (semester.year, semester.semester)
        for semester in plan.get_all_semesters()
    ]

    assert actual == optimizer_semester_dates[:3]


def test_build_academic_plan_credit_limits(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify that student credit limits are preserved."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    for semester in plan.get_all_semesters():
        assert semester.min_credits == (
            planning_student.min_credits_per_semester
        )

        assert semester.max_credits == (
            planning_student.max_credits_per_semester
        )


def test_build_academic_plan_canonical_courses(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify reconstruction using canonical catalog objects."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    for semester in plan.get_all_semesters():
        for course in semester.get_all_courses():
            assert course is optimizer.catalog.get_course(
                course.course_id
            )


def test_build_academic_plan_deterministic_order(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify deterministic course insertion order."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    for semester in plan.get_all_semesters():
        course_ids = [
            course.course_id
            for course in semester.get_all_courses()
        ]

        assert course_ids == sorted(course_ids)


def test_build_academic_plan_no_trailing_semesters(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates
):
    """Verify that unused future semesters are not included."""
    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    assert not plan.contains_semester(2029, "Spring")


def test_build_academic_plan_empty_state(
    optimizer,
    planning_student,
    optimizer_semester_dates
):
    """Verify reconstruction of an empty academic plan."""
    state = optimizer._create_initial_state(planning_student)

    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        state,
        optimizer_semester_dates
    )

    assert plan.get_semester_count() == 0
    assert plan.get_total_credits() == 0
    assert plan.get_all_course_ids() == set()


def test_build_academic_plan_excludes_completed_courses(
    optimizer,
    student
):
    """Verify that previously completed courses are not rescheduled."""
    state = optimizer._create_initial_state(student)

    state = state.advance(
        frozenset({"MCS-201"})
    )

    plan = optimizer._build_academic_plan(
        "OPT-001",
        student,
        state,
        [(2027, "Spring")]
    )

    assert plan.get_all_course_ids() == {"MCS-201"}


def test_build_academic_plan_empty_semester(
    optimizer,
    planning_student
):
    """Verify that explicitly scheduled empty semesters are preserved."""
    state = SearchState(0, frozenset())

    state = state.advance(frozenset())

    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        state,
        [(2027, "Spring")]
    )

    assert plan.get_semester_count() == 1
    assert plan.get_total_credits() == 0

# Academic plan reconstruction error tests

def test_build_academic_plan_insufficient_dates(
    optimizer,
    planning_student,
    completed_search_state
):
    """Verify rejection of scheduling history exceeding the timeline."""
    with pytest.raises(ValueError, match="planning timeline"):
        optimizer._build_academic_plan(
            "OPT-001",
            planning_student,
            completed_search_state,
            [(2027, "Fall")]
        )


def test_build_academic_plan_unknown_course(
    optimizer,
    planning_student
):
    """Verify rejection of unknown scheduled courses."""
    state = SearchState(0, frozenset())

    state = state.advance(
        frozenset({"UNKNOWN"})
    )

    with pytest.raises(ValueError, match="does not exist"):
        optimizer._build_academic_plan(
            "OPT-001",
            planning_student,
            state,
            [(2027, "Spring")]
        )


def test_build_academic_plan_unavailable_course(
    optimizer,
    planning_student
):
    """Verify rejection of a course unavailable during its semester."""
    state = SearchState(
        0,
        frozenset({"MCS-101"})
    )

    state = state.advance(
        frozenset({"MCS-102"})
    )

    with pytest.raises(ValueError):
        optimizer._build_academic_plan(
            "OPT-001",
            planning_student,
            state,
            [(2027, "Fall")]
        )


def test_build_academic_plan_excessive_credits(
    optimizer,
    planning_student
):
    """Verify rejection of an overloaded semester."""
    planning_student.min_credits_per_semester = 0
    planning_student.max_credits_per_semester = 4

    state = SearchState(0, frozenset())

    state = state.advance(
        frozenset({"MCS-101", "MCS-201"})
    )

    with pytest.raises(ValueError):
        optimizer._build_academic_plan(
            "OPT-001",
            planning_student,
            state,
            [(2027, "Spring")]
        )


def test_build_academic_plan_duplicate_semester_dates(
    optimizer,
    planning_student
):
    """Verify rejection of duplicate semester dates."""
    state = SearchState(0, frozenset())

    state = state.advance(frozenset({"MCS-101"}))
    state = state.advance(frozenset({"MCS-201"}))

    with pytest.raises(ValueError):
        optimizer._build_academic_plan(
            "OPT-001",
            planning_student,
            state,
            [
                (2027, "Spring"),
                (2027, "Spring")
            ]
        )

# Search component integration tests

def test_search_components_complete_valid_plan(
    optimizer,
    planning_student,
    full_cs_program
):
    """Verify integration of the academic search components."""
    planning_student.min_credits_per_semester = 4

    semester_dates = [
        (2027, "Fall"),
        (2028, "Spring"),
        (2028, "Fall")
    ]

    selections = [
        frozenset({"MCS-101", "MCS-201"}),
        frozenset({"MCS-102"}),
        frozenset({"MCS-301"})
    ]

    state = optimizer._create_initial_state(planning_student)

    for (_, semester), selection in zip(
        semester_dates,
        selections
    ):
        eligible = optimizer._get_eligible_courses(
            state,
            semester
        )

        combinations = optimizer._generate_semester_combinations(
            eligible,
            planning_student.min_credits_per_semester,
            planning_student.max_credits_per_semester
        )

        assert selection in combinations

        state = state.advance(selection)

    assert optimizer._are_requirements_satisfied(
        state,
        planning_student,
        [full_cs_program]
    )

    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        state,
        semester_dates
    )

    validation = optimizer.validator.validate(
        plan,
        planning_student,
        [full_cs_program]
    )

    assert validation.is_valid
    assert plan.get_total_credits() == 16


def test_search_components_plan_scoring(
    optimizer,
    planning_student,
    completed_search_state,
    optimizer_semester_dates,
    full_cs_program
):
    """Verify that reconstructed valid plans can be scored."""
    planning_student.min_credits_per_semester = 4

    plan = optimizer._build_academic_plan(
        "OPT-001",
        planning_student,
        completed_search_state,
        optimizer_semester_dates
    )

    validation = optimizer.validator.validate(
        plan,
        planning_student,
        [full_cs_program]
    )

    assert validation.is_valid

    score = optimizer.scorer.score_plan(
        plan,
        planning_student,
        optimizer.catalog,
        2027,
        "Fall"
    )

    assert isinstance(score, PlanScore)


def test_search_components_independent_branches(
    optimizer,
    planning_student
):
    """Verify that alternative scheduling branches remain independent."""
    initial = optimizer._create_initial_state(planning_student)

    branch_a = initial.advance(
        frozenset({"MCS-101"})
    )

    branch_b = initial.advance(
        frozenset({"MCS-201"})
    )

    eligible_a = optimizer._get_eligible_courses(
        branch_a,
        "Spring"
    )

    eligible_b = optimizer._get_eligible_courses(
        branch_b,
        "Spring"
    )

    assert {course.course_id for course in eligible_a} == {
        "MCS-102",
        "MCS-201"
    }

    assert {course.course_id for course in eligible_b} == {
        "MCS-101"
    }

    assert initial.completed_courses == frozenset()


def test_search_components_prevent_same_semester_prerequisites(
    optimizer,
    planning_student
):
    """Verify that prerequisites cannot be completed concurrently."""
    state = optimizer._create_initial_state(planning_student)

    eligible = optimizer._get_eligible_courses(
        state,
        "Spring"
    )

    combinations = optimizer._generate_semester_combinations(
        eligible,
        0,
        18
    )

    assert all(
        "MCS-102" not in selection
        for selection in combinations
    )

@pytest.fixture
def search_catalog() -> CourseCatalog:
    """Create a small catalog with predictable search outcomes."""
    catalog = CourseCatalog()

    catalog.add_course(create_test_course("A", 4))
    catalog.add_course(create_test_course("B", 4, ["A"]))
    catalog.add_course(create_test_course("C", 4))

    return catalog


@pytest.fixture
def search_optimizer(search_catalog) -> PlanOptimizer:
    """Create an optimizer for recursive search testing."""
    return PlanOptimizer(search_catalog)


@pytest.fixture
def search_student() -> Student:
    """Create a student with two available semesters."""
    return Student(
        student_id="SEARCH-001",
        name="Search Test Student",
        majors=["Test Program"],
        minors=[],
        completed_courses=set(),
        graduation_year=2027,
        graduation_semester="Fall",
        min_credits_per_semester=4,
        max_credits_per_semester=8
    )


@pytest.fixture
def search_program() -> DegreeProgram:
    """Create a degree program requiring all search courses."""
    program = DegreeProgram(
        program_id="SEARCH-PROGRAM",
        name="Test Program",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="SEARCH-CORE",
            name="Required Courses",
            required_courses={"A", "B", "C"}
        )
    )

    return program


@pytest.fixture
def search_dates() -> list[tuple[int, str]]:
    """Create a two-semester planning timeline."""
    return [
        (2027, "Spring"),
        (2027, "Fall")
    ]


@pytest.fixture
def search_preferences() -> OptimizationPreferences:
    """Create default optimization preferences."""
    return OptimizationPreferences()

def run_test_search(
    optimizer: PlanOptimizer,
    student: Student,
    program: DegreeProgram,
    semester_dates: list[tuple[int, str]],
    preferences: OptimizationPreferences,
    max_states: int | None = None
) -> OptimizationResult:
    """Execute recursive search using a standard configuration."""
    return optimizer._search(
        plan_id="TEST-OPT",
        student=student,
        programs=[program],
        semester_dates=semester_dates,
        preferences=preferences,
        max_states=max_states
    )

def test_search_finds_valid_plan(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that recursive search discovers a valid plan."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.is_successful
    assert result.is_optimal
    assert result.search_completed

    assert result.plan is not None
    assert result.score is not None
    assert result.validation_result is not None
    assert result.validation_result.is_valid

    assert result.plan.get_all_course_ids() == {
        "A", "B", "C"
    }

    assert result.plan.get_total_credits() == 12
    assert result.plan.get_semester_count() == 2

def test_search_explores_expected_states(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify search statistics against a manually derived tree."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.states_explored == 8
    assert result.valid_plans_found == 2
    assert result.search_completed

def test_search_retains_first_equal_solution(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify deterministic tie-breaking between equal plans."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.plan is not None

    first_semester = result.plan.get_semester(
        2027, "Spring"
    )

    second_semester = result.plan.get_semester(
        2027, "Fall"
    )

    assert first_semester is not None
    assert second_semester is not None

    assert {
        course.course_id
        for course in first_semester.get_all_courses()
    } == {"A", "C"}

    assert {
        course.course_id
        for course in second_semester.get_all_courses()
    } == {"B"}

def test_search_calculates_expected_score(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify penalties against independent calculations."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.score is not None

    score = result.score

    assert score.early_graduation_penalty == pytest.approx(1.0)
    assert score.workload_balance_penalty == pytest.approx(0.5)
    assert score.unnecessary_courses_penalty == pytest.approx(1.0)
    assert score.unnecessary_credits_penalty == pytest.approx(1.0)
    assert score.heavy_workload_penalty == pytest.approx(0.625)
    assert score.graduation_date_penalty == pytest.approx(0.0)

    assert score.calculate_weighted_score(
        search_preferences
    ) == pytest.approx(17.875 / 23)

def test_search_handles_impossible_deadline(
    search_optimizer,
    search_student,
    search_program,
    search_preferences
):
    """Verify that impossible graduation deadlines are handled."""
    search_student.graduation_semester = "Spring"

    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        [(2027, "Spring")],
        search_preferences
    )

    assert not result.is_successful
    assert not result.is_optimal
    assert result.search_completed

    assert result.plan is None
    assert result.score is None
    assert result.validation_result is None

    assert result.valid_plans_found == 0
    assert result.states_explored == 1

def test_search_handles_insufficient_credit_capacity(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that courses exceeding semester capacity are rejected."""
    search_student.min_credits_per_semester = 1
    search_student.max_credits_per_semester = 3

    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert not result.is_successful
    assert result.search_completed
    assert result.valid_plans_found == 0
    assert result.states_explored == 1

def test_search_handles_completed_degree(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that completed degrees require no additional courses."""
    search_student.completed_courses = {"A", "B", "C"}

    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.is_successful
    assert result.is_optimal
    assert result.search_completed

    assert result.states_explored == 1
    assert result.valid_plans_found == 1

    assert result.plan is not None
    assert result.plan.get_semester_count() == 0
    assert result.plan.get_total_credits() == 0
    assert result.plan.get_all_course_ids() == set()

@pytest.mark.parametrize(
    "max_states,expected_states,expected_valid_plans,"
    "expected_success,expected_completion",
[
    (1, 1, 0, False, False),
    (2, 2, 0, False, False),
    (3, 3, 1, True, False),
    (4, 4, 1, True, False),
    (5, 5, 2, True, False),
    (6, 6, 2, True, False),
    (7, 7, 2, True, False),
    (8, 8, 2, True, True),
    (9, 8, 2, True, True),
    (10, 8, 2, True, True),
    (100, 8, 2, True, True),
    (None, 8, 2, True, True)
]
)
def test_search_state_limits(
    max_states,
    expected_states,
    expected_valid_plans,
    expected_success,
    expected_completion,
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify search interruption and exact budget boundaries."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences,
        max_states=max_states
    )

    assert result.states_explored == expected_states

    assert (
        result.valid_plans_found
        == expected_valid_plans
    )

    assert result.is_successful is expected_success
    assert result.search_completed is expected_completion

    assert result.is_optimal is (
        expected_success and expected_completion
    )

@pytest.mark.parametrize(
    "max_states",
    [
        0,
        -1,
        -100,
        1.5,
        "100",
        True,
        False
    ]
)
def test_search_rejects_invalid_state_limits(
    max_states,
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify rejection of invalid search budgets."""
    with pytest.raises(ValueError):
        run_test_search(
            search_optimizer,
            search_student,
            search_program,
            search_dates,
            search_preferences,
            max_states=max_states
        )


def test_search_rejects_empty_timeline(
    search_optimizer,
    search_student,
    search_program,
    search_preferences
):
    """Verify that search requires a planning timeline."""
    with pytest.raises(ValueError):
        run_test_search(
            search_optimizer,
            search_student,
            search_program,
            [],
            search_preferences
        )

def test_search_preserves_student_data(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that optimization does not modify student data."""
    original_courses = search_student.completed_courses.copy()
    original_majors = search_student.majors.copy()
    original_minors = search_student.minors.copy()

    original_year = search_student.graduation_year
    original_semester = search_student.graduation_semester

    original_minimum = search_student.min_credits_per_semester
    original_maximum = search_student.max_credits_per_semester

    run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert search_student.completed_courses == original_courses
    assert search_student.majors == original_majors
    assert search_student.minors == original_minors

    assert search_student.graduation_year == original_year
    assert search_student.graduation_semester == original_semester

    assert (
        search_student.min_credits_per_semester
        == original_minimum
    )

    assert (
        search_student.max_credits_per_semester
        == original_maximum
    )


def test_search_preserves_catalog(
    search_optimizer,
    search_catalog,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that optimization preserves catalog course data."""
    original_courses = search_catalog.get_all_courses()

    original_data = {
        course.course_id: (
            course.name,
            course.credits,
            course.prerequisites.copy(),
            course.requirements.copy(),
            course.offered_semesters.copy()
        )
        for course in original_courses
    }

    run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert search_catalog.get_all_courses() == original_courses

    for course in search_catalog.get_all_courses():
        assert (
            course.name,
            course.credits,
            course.prerequisites,
            course.requirements,
            course.offered_semesters
        ) == original_data[course.course_id]

def test_repeated_searches_are_independent(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that repeated searches do not accumulate state."""
    first = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    second = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert first.states_explored == second.states_explored
    assert first.valid_plans_found == second.valid_plans_found
    assert first.score == second.score

    assert first.plan is not None
    assert second.plan is not None

    assert first.plan is not second.plan

    assert (
        first.plan.get_all_course_ids()
        == second.plan.get_all_course_ids()
    )


def test_interrupted_search_does_not_affect_next_search(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that interruption does not affect later searches."""
    interrupted = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences,
        max_states=1
    )

    completed = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert not interrupted.search_completed
    assert not interrupted.is_successful

    assert completed.search_completed
    assert completed.is_successful
    assert completed.is_optimal

    assert completed.states_explored == 8
    assert completed.valid_plans_found == 2

def test_search_respects_prerequisite_order(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify that prerequisites precede dependent courses."""
    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.plan is not None

    first_semester = result.plan.get_semester(
        2027, "Spring"
    )

    second_semester = result.plan.get_semester(
        2027, "Fall"
    )

    assert first_semester is not None
    assert second_semester is not None

    assert first_semester.contains_course("A")
    assert not first_semester.contains_course("B")
    assert second_semester.contains_course("B")

def run_input_validation(
    optimizer: PlanOptimizer,
    student: Student,
    program: DegreeProgram,
    **overrides
) -> None:
    """Validate optimization inputs with optional replacements.

    Args:
        optimizer: Optimizer responsible for validation.
        student: Default student for validation.
        program: Default degree program.
        **overrides: Input values replacing the defaults.
    """
    inputs = {
        "plan_id": "TEST-OPT",
        "student": student,
        "programs": [program],
        "preferences": OptimizationPreferences(),
        "max_states": 100_000
    }

    inputs.update(overrides)

    optimizer._validate_optimization_inputs(**inputs)

def test_validate_optimization_inputs_valid(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that valid optimization inputs are accepted."""
    run_input_validation(
        search_optimizer,
        search_student,
        search_program
    )


@pytest.mark.parametrize(
    "max_states",
    [None, 1, 100, 100_000]
)
def test_validate_inputs_valid_search_limits(
    max_states,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that supported search limits are accepted."""
    run_input_validation(
        search_optimizer,
        search_student,
        search_program,
        max_states=max_states
    )

@pytest.mark.parametrize(
    "plan_id",
    [None, 1, 1.5, True, [], {}]
)
def test_validate_inputs_invalid_plan_id_type(
    plan_id,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that plan IDs must be strings."""
    with pytest.raises(TypeError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            plan_id=plan_id
        )


@pytest.mark.parametrize(
    "plan_id",
    ["", " ", "   ", "\t", "\n"]
)
def test_validate_inputs_empty_plan_id(
    plan_id,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that empty plan IDs are rejected."""
    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            plan_id=plan_id
        )

@pytest.mark.parametrize(
    "invalid_student",
    [None, "student", 1, True, [], {}]
)
def test_validate_inputs_invalid_student(
    invalid_student,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that student inputs must be Student objects."""
    with pytest.raises(TypeError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            student=invalid_student
        )

def run_input_validation(
    optimizer: PlanOptimizer,
    default_student: Student,
    program: DegreeProgram,
    **overrides
) -> None:
    """Validate optimization inputs with optional replacements.

    Args:
        optimizer: Optimizer responsible for validation.
        default_student: Default student for validation.
        program: Default degree program.
        **overrides: Input values replacing the defaults.
    """
    inputs = {
        "plan_id": "TEST-OPT",
        "student": default_student,
        "programs": [program],
        "preferences": OptimizationPreferences(),
        "max_states": 100_000
    }

    inputs.update(overrides)

    optimizer._validate_optimization_inputs(**inputs)

@pytest.mark.parametrize(
    "programs",
    [None, (), {}, "program", 1, True]
)
def test_validate_inputs_invalid_program_collection(
    programs,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that programs must be provided as a list."""
    with pytest.raises(TypeError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            programs=programs
        )


def test_validate_inputs_empty_program_list(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that at least one program is required."""
    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            programs=[]
        )


@pytest.mark.parametrize(
    "invalid_program",
    [None, "program", 1, True, [], {}]
)
def test_validate_inputs_invalid_program_object(
    invalid_program,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that program lists contain DegreeProgram objects."""
    with pytest.raises(TypeError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            programs=[search_program, invalid_program]
        )

@pytest.mark.parametrize(
    "preferences",
    [None, "preferences", 1, True, [], {}]
)
def test_validate_inputs_invalid_preferences(
    preferences,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that preferences have the required object type."""
    with pytest.raises(TypeError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            preferences=preferences
        )

@pytest.mark.parametrize(
    "max_states",
    [0, -1, -100, 1.5, "100", True, False]
)
def test_validate_inputs_invalid_search_limits(
    max_states,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that invalid search limits are rejected."""
    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            max_states=max_states
        )

@pytest.mark.parametrize(
    "minimum",
    [-1, -10, float("inf"), float("-inf"), float("nan")]
)
def test_validate_inputs_invalid_minimum_credits(
    minimum,
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of invalid minimum credit limits."""
    search_student.min_credits_per_semester = minimum

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


@pytest.mark.parametrize(
    "maximum",
    [0, -1, -10, float("inf"), float("-inf"), float("nan")]
)
def test_validate_inputs_invalid_maximum_credits(
    maximum,
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of invalid maximum credit limits."""
    search_student.max_credits_per_semester = maximum

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


def test_validate_inputs_minimum_exceeds_maximum(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that minimum credits cannot exceed maximum credits."""
    search_student.min_credits_per_semester = 12
    search_student.max_credits_per_semester = 8

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


@pytest.mark.parametrize(
    "minimum,maximum",
    [(0, 8), (4, 4), (4, 8), (0.5, 8.5)]
)
def test_validate_inputs_valid_credit_limits(
    minimum,
    maximum,
    search_optimizer,
    search_student,
    search_program
):
    """Verify acceptance of valid credit configurations."""
    search_student.min_credits_per_semester = minimum
    search_student.max_credits_per_semester = maximum

    run_input_validation(
        search_optimizer,
        search_student,
        search_program
    )

@pytest.mark.parametrize(
    "completed_courses",
    [
        {"UNKNOWN"},
        {"A", "UNKNOWN"},
        {"A", "B", "UNKNOWN"}
    ]
)
def test_validate_inputs_unknown_completed_courses(
    completed_courses,
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of unknown completed course IDs."""
    search_student.completed_courses = completed_courses

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


@pytest.mark.parametrize(
    "completed_courses",
    [
        set(),
        {"A"},
        {"A", "B"},
        {"A", "B", "C"}
    ]
)
def test_validate_inputs_known_completed_courses(
    completed_courses,
    search_optimizer,
    search_student,
    search_program
):
    """Verify acceptance of known completed course IDs."""
    search_student.completed_courses = completed_courses

    run_input_validation(
        search_optimizer,
        search_student,
        search_program
    )

@pytest.mark.parametrize(
    "credits",
    [-1, -4, float("inf"), float("-inf"), float("nan")]
)
def test_validate_inputs_invalid_catalog_credits(
    credits,
    search_optimizer,
    search_catalog,
    search_student,
    search_program
):
    """Verify rejection of invalid catalog credit values."""
    course = search_catalog.get_course("A")

    assert course is not None

    course.credits = credits

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


@pytest.mark.parametrize(
    "credits",
    [0, 0.5, 1, 4, 8]
)
def test_validate_inputs_valid_catalog_credits(
    credits,
    search_optimizer,
    search_catalog,
    search_student,
    search_program
):
    """Verify acceptance of valid catalog credit values."""
    course = search_catalog.get_course("A")

    assert course is not None

    course.credits = credits

    run_input_validation(
        search_optimizer,
        search_student,
        search_program
    )

def test_validate_inputs_empty_degree_program(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that programs must contain requirements."""
    empty_program = DegreeProgram(
        program_id="EMPTY",
        name="Empty Program",
        program_type=ProgramType.MAJOR
    )

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program,
            programs=[empty_program]
        )


def test_validate_inputs_unknown_required_course(
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of requirements referencing unknown courses."""
    search_program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="UNKNOWN-CORE",
            name="Unknown Required Course",
            required_courses={"UNKNOWN"}
        )
    )

    with pytest.raises(ValueError):
        run_input_validation(
            search_optimizer,
            search_student,
            search_program
        )


def test_validate_inputs_multiple_valid_programs(
    search_optimizer,
    search_student,
    search_program
):
    """Verify acceptance of multiple valid degree programs."""
    minor = DegreeProgram(
        program_id="TEST-MINOR",
        name="Test Minor",
        program_type=ProgramType.MINOR
    )

    minor.add_requirement(
        RequiredCourseRequirement(
            requirement_id="MINOR-CORE",
            name="Minor Required Courses",
            required_courses={"A", "C"}
        )
    )

    run_input_validation(
        search_optimizer,
        search_student,
        search_program,
        programs=[search_program, minor]
    )

def run_public_optimization(
    optimizer: PlanOptimizer,
    default_student: Student,
    program: DegreeProgram,
    **overrides
) -> OptimizationResult:
    """Execute optimization through the public interface.

    Args:
        optimizer: Academic plan optimizer.
        default_student: Default student for optimization.
        program: Default degree program.
        **overrides: Optional replacements for default inputs.

    Returns:
        Result produced by the optimizer.
    """
    inputs = {
        "plan_id": "PUBLIC-OPT",
        "student": default_student,
        "programs": [program],
        "start_year": 2027,
        "start_semester": "Spring"
    }

    inputs.update(overrides)

    return optimizer.optimize_plan(**inputs)

def test_optimize_plan_success(
    search_optimizer,
    search_student,
    search_program
):
    """Verify successful optimization through the public interface."""
    result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program
    )

    assert isinstance(result, OptimizationResult)

    assert result.is_successful
    assert result.is_optimal
    assert result.search_completed

    assert result.plan is not None
    assert result.score is not None
    assert result.validation_result is not None

    assert result.validation_result.is_valid

    assert result.plan.get_all_course_ids() == {
        "A", "B", "C"
    }

    assert result.plan.get_total_credits() == 12
    assert result.plan.get_semester_count() == 2

@pytest.mark.parametrize(
    "plan_id",
    [
        "OPT-001",
        "STUDENT-PLAN",
        "CUSTOM-ID",
        "  OPT-002  "
    ]
)
def test_optimize_plan_preserves_identification(
    plan_id,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that generated plans retain their identifiers."""
    result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        plan_id=plan_id
    )

    assert result.plan is not None
    assert result.plan.plan_id == plan_id.strip()

    assert (
        result.plan.student_id
        == search_student.student_id
    )

def test_optimize_plan_default_preferences(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that omitted preferences use the defaults."""
    default_result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program
    )

    explicit_result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        preferences=OptimizationPreferences()
    )

    assert default_result.is_successful
    assert explicit_result.is_successful

    assert default_result.score == explicit_result.score

    assert (
        default_result.states_explored
        == explicit_result.states_explored
    )


def test_optimize_plan_none_preferences(
    search_optimizer,
    search_student,
    search_program
):
    """Verify that None activates default preferences."""
    default_result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program
    )

    none_result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        preferences=None
    )

    assert default_result.score == none_result.score
    assert none_result.is_successful

@pytest.fixture
def preference_catalog() -> CourseCatalog:
    """Create independent courses for preference testing."""
    catalog = CourseCatalog()

    for course_id in ["A", "B", "C", "D"]:
        catalog.add_course(
            create_test_course(course_id, 4)
        )

    return catalog


@pytest.fixture
def preference_optimizer(
    preference_catalog
) -> PlanOptimizer:
    """Create an optimizer for preference testing."""
    return PlanOptimizer(preference_catalog)


@pytest.fixture
def preference_student(search_student) -> Student:
    """Create a student with flexible scheduling constraints."""
    search_student.graduation_year = 2028
    search_student.graduation_semester = "Fall"

    search_student.min_credits_per_semester = 4
    search_student.max_credits_per_semester = 16

    return search_student


@pytest.fixture
def preference_program() -> DegreeProgram:
    """Create a program requiring four independent courses."""
    program = DegreeProgram(
        program_id="PREFERENCE-PROGRAM",
        name="Preference Test Program",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="PREFERENCE-CORE",
            name="Required Courses",
            required_courses={"A", "B", "C", "D"}
        )
    )

    return program

def test_optimize_plan_prioritizes_early_graduation(
    preference_optimizer,
    preference_student,
    preference_program
):
    """Verify that early graduation preferences minimize duration."""
    preferences = OptimizationPreferences(
        early_graduation_weight=5,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    result = run_public_optimization(
        preference_optimizer,
        preference_student,
        preference_program,
        preferences=preferences
    )

    assert result.is_successful
    assert result.is_optimal

    assert result.plan is not None
    assert result.score is not None

    assert result.plan.get_semester_count() == 1
    assert result.plan.get_total_credits() == 16

    assert (
        result.score.early_graduation_penalty
        == pytest.approx(0.25)
    )

    assert score_is_expected(
        result,
        preferences,
        0.25
    )

def score_is_expected(
    result: OptimizationResult,
    preferences: OptimizationPreferences,
    expected_score: float
) -> bool:
    """Check a result against an independently calculated score."""
    assert result.score is not None

    return (
        result.score.calculate_weighted_score(preferences)
        == pytest.approx(expected_score)
    )

def test_optimize_plan_prioritizes_light_workloads(
    preference_optimizer,
    preference_student,
    preference_program
):
    """Verify that workload preferences distribute coursework."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=5,
        graduation_date_weight=0
    )

    result = run_public_optimization(
        preference_optimizer,
        preference_student,
        preference_program,
        preferences=preferences
    )

    assert result.is_successful
    assert result.is_optimal

    assert result.plan is not None
    assert result.score is not None

    assert result.plan.get_semester_count() == 4
    assert result.plan.get_total_credits() == 16

    for semester in result.plan.get_all_semesters():
        assert semester.get_total_credits() == 4

    assert (
        result.score.heavy_workload_penalty
        == pytest.approx(0.0625)
    )

    assert score_is_expected(
        result,
        preferences,
        0.0625
    )

def test_optimize_plan_prioritizes_graduation_date(
    preference_optimizer,
    preference_student,
    preference_program
):
    """Verify that desired-date preferences influence scheduling."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=5
    )

    result = run_public_optimization(
        preference_optimizer,
        preference_student,
        preference_program,
        preferences=preferences
    )

    assert result.is_successful
    assert result.is_optimal

    assert result.plan is not None
    assert result.score is not None

    last_semester = result.plan.get_last_semester()

    assert last_semester is not None
    assert last_semester.year == 2028
    assert last_semester.semester == "Fall"

    assert (
        result.score.graduation_date_penalty
        == pytest.approx(0.0)
    )

def test_optimize_plan_zero_weight_preferences(
    search_optimizer,
    search_student,
    search_program
):
    """Verify optimization when all objectives are disabled."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        preferences=preferences
    )

    assert result.is_successful
    assert result.is_optimal

    assert score_is_expected(
        result,
        preferences,
        0.0
    )

@pytest.mark.parametrize(
    "semester",
    [
        "Spring",
        "spring",
        "SPRING",
        " Spring ",
        "sPrInG"
    ]
)
def test_optimize_plan_normalizes_semester(
    semester,
    search_optimizer,
    search_student,
    search_program
):
    """Verify normalization of starting semester names."""
    result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        start_semester=semester
    )

    assert result.is_successful
    assert result.plan is not None

    first_semester = result.plan.get_first_semester()

    assert first_semester is not None
    assert first_semester.semester == "Spring"
    assert first_semester.year == 2027

@pytest.mark.parametrize(
    "start_year",
    [None, "2027", 2027.5, True, False]
)
def test_optimize_plan_invalid_start_year_type(
    start_year,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that starting years must be integers."""
    with pytest.raises(TypeError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            start_year=start_year
        )


@pytest.mark.parametrize(
    "start_year",
    [0, -1, -2027]
)
def test_optimize_plan_invalid_start_year_value(
    start_year,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that starting years must be positive."""
    with pytest.raises(ValueError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            start_year=start_year
        )


@pytest.mark.parametrize(
    "start_semester",
    [None, 1, True, [], {}]
)
def test_optimize_plan_invalid_semester_type(
    start_semester,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that semester names must be strings."""
    with pytest.raises(TypeError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            start_semester=start_semester
        )


@pytest.mark.parametrize(
    "start_semester",
    ["Summer", "Winter", "", "Autumn", "Invalid"]
)
def test_optimize_plan_invalid_semester_value(
    start_semester,
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of unsupported semesters."""
    with pytest.raises(ValueError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            start_semester=start_semester
        )


def test_optimize_plan_start_after_deadline(
    search_optimizer,
    search_student,
    search_program
):
    """Verify rejection of reversed planning timelines."""
    with pytest.raises(ValueError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            start_year=2028,
            start_semester="Spring"
        )

@pytest.mark.parametrize(
    "graduation_year",
    [None, "2027", 2027.5, True, False]
)
def test_optimize_plan_invalid_graduation_year_type(
    graduation_year,
    search_optimizer,
    search_student,
    search_program
):
    """Verify validation of modified graduation years."""
    search_student.graduation_year = graduation_year

    with pytest.raises(TypeError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program
        )


@pytest.mark.parametrize(
    "graduation_semester",
    [None, 1, True, [], {}]
)
def test_optimize_plan_invalid_graduation_semester_type(
    graduation_semester,
    search_optimizer,
    search_student,
    search_program
):
    """Verify validation of modified graduation semesters."""
    search_student.graduation_semester = graduation_semester

    with pytest.raises(TypeError):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program
        )

def test_optimize_plan_multiple_programs(
    search_optimizer,
    search_student
):
    """Verify optimization across multiple degree programs."""
    major = DegreeProgram(
        program_id="MAJOR",
        name="Test Major",
        program_type=ProgramType.MAJOR
    )

    major.add_requirement(
        RequiredCourseRequirement(
            requirement_id="MAJOR-CORE",
            name="Major Requirements",
            required_courses={"A", "B"}
        )
    )

    minor = DegreeProgram(
        program_id="MINOR",
        name="Test Minor",
        program_type=ProgramType.MINOR
    )

    minor.add_requirement(
        RequiredCourseRequirement(
            requirement_id="MINOR-CORE",
            name="Minor Requirements",
            required_courses={"A", "C"}
        )
    )

    result = search_optimizer.optimize_plan(
        plan_id="MULTI-PROGRAM",
        student=search_student,
        programs=[major, minor],
        start_year=2027,
        start_semester="Spring"
    )

    assert result.is_successful
    assert result.is_optimal

    assert result.plan is not None

    assert result.plan.get_all_course_ids() == {
        "A", "B", "C"
    }

    assert result.plan.get_total_credits() == 12

@pytest.mark.parametrize(
    "max_states,expected_success,expected_completion",
    [
        (1, False, False),
        (3, True, False),
        (9, True, True),
        (None, True, True)
    ]
)
def test_optimize_plan_search_limits(
    max_states,
    expected_success,
    expected_completion,
    search_optimizer,
    search_student,
    search_program
):
    """Verify search limits through the public interface."""
    result = run_public_optimization(
        search_optimizer,
        search_student,
        search_program,
        max_states=max_states
    )

    assert result.is_successful is expected_success
    assert result.search_completed is expected_completion

    assert result.is_optimal is (
        expected_success and expected_completion
    )

    if max_states is not None:
        assert result.states_explored <= max_states

@pytest.mark.parametrize(
    "overrides,expected_exception",
    [
        ({"plan_id": ""}, ValueError),
        ({"plan_id": None}, TypeError),
        ({"student": None}, TypeError),
        ({"programs": []}, ValueError),
        ({"programs": None}, TypeError),
        ({"preferences": "invalid"}, TypeError),
        ({"max_states": 0}, ValueError),
        ({"max_states": -1}, ValueError),
        ({"max_states": True}, ValueError)
    ]
)
def test_optimize_plan_propagates_validation_errors(
    overrides,
    expected_exception,
    search_optimizer,
    search_student,
    search_program
):
    """Verify that invalid public inputs raise appropriate errors."""
    with pytest.raises(expected_exception):
        run_public_optimization(
            search_optimizer,
            search_student,
            search_program,
            **overrides
        )

@pytest.fixture
def pruning_catalog() -> CourseCatalog:
    """Create a catalog with branching prerequisite relationships."""
    catalog = CourseCatalog()

    catalog.add_course(create_test_course("A", 4))
    catalog.add_course(create_test_course("B", 4, ["A"]))
    catalog.add_course(create_test_course("C", 4, ["B", "E"]))
    catalog.add_course(create_test_course("D", 4))
    catalog.add_course(create_test_course("E", 4, ["D"]))
    catalog.add_course(create_test_course("F", 4, ["B", "E"]))

    return catalog

@pytest.mark.parametrize(
    "mandatory_courses,expected_courses",
    [
        (set(), set()),
        ({"A"}, {"A"}),
        ({"D"}, {"D"}),
        ({"B"}, {"A", "B"}),
        ({"E"}, {"D", "E"}),
        ({"C"}, {"A", "B", "C", "D", "E"}),
        ({"F"}, {"A", "B", "D", "E", "F"}),
        (
            {"C", "F"},
            {"A", "B", "C", "D", "E", "F"}
        ),
        ({"A", "B"}, {"A", "B"}),
        ({"B", "E"}, {"A", "B", "D", "E"})
    ]
)
def test_outstanding_required_courses_basic(
    mandatory_courses,
    expected_courses,
    pruning_optimizer
):
    """Verify traversal of mandatory courses and prerequisites."""
    result = pruning_optimizer._get_outstanding_required_courses(
        mandatory_courses,
        frozenset()
    )

    assert result == expected_courses

@pytest.mark.parametrize(
    "mandatory_courses,expected_courses",
    [
        (set(), set()),
        ({"A"}, {"A"}),
        ({"D"}, {"D"}),
        ({"B"}, {"A", "B"}),
        ({"E"}, {"D", "E"}),
        ({"C"}, {"A", "B", "C", "D", "E"}),
        ({"F"}, {"A", "B", "D", "E", "F"}),
        (
            {"C", "F"},
            {"A", "B", "C", "D", "E", "F"}
        ),
        ({"A", "B"}, {"A", "B"}),
        ({"B", "E"}, {"A", "B", "D", "E"})
    ]
)
def test_outstanding_required_courses_basic(
    mandatory_courses,
    expected_courses,
    pruning_optimizer
):
    """Verify traversal of mandatory courses and prerequisites."""
    result = pruning_optimizer._get_outstanding_required_courses(
        mandatory_courses,
        frozenset()
    )

    assert result == expected_courses


@pytest.fixture
def pruning_optimizer(pruning_catalog) -> PlanOptimizer:
    """Create an optimizer for constraint pruning tests."""
    return PlanOptimizer(pruning_catalog)

def test_outstanding_required_courses_shared_prerequisites(
    pruning_optimizer
):
    """Verify that shared prerequisites are counted only once."""
    result = pruning_optimizer._get_outstanding_required_courses(
        {"C", "F"},
        frozenset()
    )

    assert result == {"A", "B", "C", "D", "E", "F"}
    assert len(result) == 6

    total_credits = (
        pruning_optimizer.generator._calculate_total_credits(
            result
        )
    )

    assert total_credits == 24

def test_outstanding_required_courses_preserves_inputs(
    pruning_optimizer
):
    """Verify that prerequisite traversal preserves its inputs."""
    mandatory_courses = {"C", "F"}
    completed_courses = frozenset({"B"})

    original_mandatory = mandatory_courses.copy()
    original_completed = completed_courses

    pruning_optimizer._get_outstanding_required_courses(
        mandatory_courses,
        completed_courses
    )

    assert mandatory_courses == original_mandatory
    assert completed_courses == original_completed


def test_outstanding_required_courses_independent_results(
    pruning_optimizer
):
    """Verify that separate traversals return independent sets."""
    first_result = (
        pruning_optimizer._get_outstanding_required_courses(
            {"C"},
            frozenset()
        )
    )

    first_result.clear()

    second_result = (
        pruning_optimizer._get_outstanding_required_courses(
            {"C"},
            frozenset()
        )
    )

    assert second_result == {"A", "B", "C", "D", "E"}

def test_outstanding_required_courses_different_states(
    pruning_optimizer
):
    """Verify that traversal adapts to different search states."""
    initial_result = (
        pruning_optimizer._get_outstanding_required_courses(
            {"C"},
            frozenset()
        )
    )

    intermediate_result = (
        pruning_optimizer._get_outstanding_required_courses(
            {"C"},
            frozenset({"B"})
        )
    )

    final_result = (
        pruning_optimizer._get_outstanding_required_courses(
            {"C"},
            frozenset({"B", "E"})
        )
    )

    assert initial_result == {"A", "B", "C", "D", "E"}
    assert intermediate_result == {"C", "D", "E"}
    assert final_result == {"C"}

@pytest.mark.parametrize(
    "mandatory_courses,completed_courses,expected_courses",
    [
        ({"A"}, {"A"}, set()),
        ({"B"}, {"A"}, {"B"}),
        ({"B"}, {"B"}, set()),
        ({"C"}, {"A"}, {"B", "C", "D", "E"}),
        ({"C"}, {"B"}, {"C", "D", "E"}),
        ({"C"}, {"E"}, {"A", "B", "C"}),
        ({"C"}, {"B", "E"}, {"C"}),
        ({"C"}, {"C"}, set()),
        ({"C", "F"}, {"B", "E"}, {"C", "F"}),
        ({"C", "F"}, {"C"}, {"A", "B", "D", "E", "F"}),
        ({"C", "F"}, {"C", "F"}, set()),
        ({"C"}, {"A", "B", "D", "E"}, {"C"}),
        (
            {"C", "F"},
            {"A", "B", "C", "D", "E", "F"},
            set()
        ),
        ({"A", "C"}, {"B", "E"}, {"A", "C"})
    ]
)
def test_outstanding_required_courses_completed(
    mandatory_courses,
    completed_courses,
    expected_courses,
    pruning_optimizer
):
    """Verify that traversal stops at completed courses."""
    result = pruning_optimizer._get_outstanding_required_courses(
        mandatory_courses,
        frozenset(completed_courses)
    )

    assert result == expected_courses

def create_pruning_program(
    required_courses: set[str],
    program_id: str = "PRUNING-PROGRAM"
) -> DegreeProgram:
    """Create a degree program for constraint pruning tests.

    Args:
        required_courses: Mandatory course IDs.
        program_id: Unique degree program identifier.

    Returns:
        Degree program containing a required course requirement.
    """
    program = DegreeProgram(
        program_id=program_id,
        name="Pruning Test Program",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id=f"{program_id}-CORE",
            name="Required Courses",
            required_courses=required_courses
        )
    )

    return program


@pytest.fixture
def pruning_program() -> DegreeProgram:
    """Create a program requiring courses C and F."""
    return create_pruning_program({"C", "F"})


@pytest.fixture
def pruning_student(search_student) -> Student:
    """Create a student for credit capacity testing."""
    search_student.graduation_year = 2028
    search_student.graduation_semester = "Fall"
    search_student.min_credits_per_semester = 0
    search_student.max_credits_per_semester = 8

    return search_student


@pytest.fixture
def pruning_dates() -> list[tuple[int, str]]:
    """Create a four-semester planning timeline."""
    return [
        (2027, "Spring"),
        (2027, "Fall"),
        (2028, "Spring"),
        (2028, "Fall")
    ]

def run_credit_capacity_check(
    optimizer: PlanOptimizer,
    student: Student,
    programs: list[DegreeProgram],
    semester_dates: list[tuple[int, str]],
    state: SearchState | None = None
) -> bool:
    """Execute credit capacity pruning for a search state.

    Args:
        optimizer: Optimizer performing the feasibility check.
        student: Student being evaluated.
        programs: Degree programs being pursued.
        semester_dates: Complete planning timeline.
        state: Optional existing search state.

    Returns:
        Whether sufficient credit capacity remains.
    """
    if state is None:
        state = optimizer._create_initial_state(student)

    return optimizer._has_sufficient_credit_capacity(
        state,
        student,
        programs,
        semester_dates
    )

@pytest.mark.parametrize(
    "maximum_credits,expected",
    [
        (1, False),
        (2, False),
        (4, False),
        (5, False),
        (5.5, False),
        (6, True),
        (6.5, True),
        (7, True),
        (8, True),
        (12, True),
        (16, True),
        (24, True)
    ]
)
def test_credit_capacity_boundaries(
    maximum_credits,
    expected,
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify credit capacity decisions at different limits."""
    pruning_student.max_credits_per_semester = maximum_credits

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        pruning_dates
    )

    assert result is expected

@pytest.mark.parametrize(
    "semester_count,expected",
    [
        (0, False),
        (1, False),
        (2, False),
        (3, True),
        (4, True)
    ]
)
def test_credit_capacity_remaining_semesters(
    semester_count,
    expected,
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify capacity based on the available semester count."""
    dates = pruning_dates[:semester_count]

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        dates
    )

    assert result is expected

@pytest.mark.parametrize(
    "completed_courses,expected",
    [
        (set(), False),
        ({"A"}, False),
        ({"D"}, False),
        ({"A", "D"}, True),
        ({"B"}, True),
        ({"E"}, True),
        ({"B", "E"}, True),
        ({"C"}, False),
        ({"F"}, False),
        ({"C", "F"}, True),
        ({"A", "B", "C", "D", "E", "F"}, True)
    ]
)
def test_credit_capacity_completed_courses(
    completed_courses,
    expected,
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify that completed courses reduce necessary credits."""
    pruning_student.completed_courses = completed_courses

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        pruning_dates[:2]
    )

    assert result is expected

def test_credit_capacity_uses_current_search_state(
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify that capacity reflects courses scheduled during search."""
    initial_state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    next_state = initial_state.advance(
        frozenset({"A", "D"})
    )

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        pruning_dates[:3],
        state=next_state
    )

    assert result is True
    assert pruning_student.completed_courses == set()

def test_credit_capacity_prunes_unproductive_state(
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify pruning when elapsed semesters reduce capacity."""
    initial_state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    next_state = initial_state.advance(frozenset())

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        pruning_dates[:3],
        state=next_state
    )

    assert result is False

def test_credit_capacity_overlapping_programs(
    pruning_optimizer,
    pruning_student,
    pruning_dates
):
    """Verify that overlapping program courses are counted once."""
    first_program = create_pruning_program(
        {"C"},
        "PROGRAM-ONE"
    )

    second_program = create_pruning_program(
        {"F"},
        "PROGRAM-TWO"
    )

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [first_program, second_program],
        pruning_dates[:3]
    )

    assert result is True

def test_credit_capacity_duplicate_requirements(
    pruning_optimizer,
    pruning_student,
    pruning_dates
):
    """Verify that identical requirements do not duplicate credits."""
    first_program = create_pruning_program(
        {"C"},
        "PROGRAM-ONE"
    )

    second_program = create_pruning_program(
        {"C"},
        "PROGRAM-TWO"
    )

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [first_program, second_program],
        pruning_dates[:3]
    )

    assert result is True

@pytest.mark.parametrize(
    "maximum_credits,expected",
    [
        (1, False),
        (1.5, False),
        (1.75, True),
        (2, True),
        (3.5, True)
    ]
)
def test_credit_capacity_fractional_credits(
    maximum_credits,
    pruning_student,
    pruning_dates,
    expected
):
    """Verify capacity calculations involving fractional credits."""
    catalog = CourseCatalog()

    catalog.add_course(create_test_course("A", 0.5))
    catalog.add_course(create_test_course("B", 1))
    catalog.add_course(create_test_course("C", 2))

    optimizer = PlanOptimizer(catalog)

    program = create_pruning_program({"A", "B", "C"})

    pruning_student.max_credits_per_semester = maximum_credits

    result = run_credit_capacity_check(
        optimizer,
        pruning_student,
        [program],
        pruning_dates[:2]
    )

    assert result is expected

def test_credit_capacity_all_requirements_completed(
    pruning_optimizer,
    pruning_student,
    pruning_program
):
    """Verify that completed requirements need no future capacity."""
    pruning_student.completed_courses = {"C", "F"}

    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        []
    )

    assert result is True

def test_credit_capacity_no_programs(
    pruning_optimizer,
    pruning_student
):
    """Verify that no mandatory requirements need no capacity."""
    result = run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [],
        []
    )

    assert result is True

def test_credit_capacity_preserves_inputs(
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify that feasibility checking does not mutate inputs."""
    pruning_student.completed_courses = {"A"}

    state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    original_completed = pruning_student.completed_courses.copy()
    original_dates = pruning_dates.copy()

    run_credit_capacity_check(
        pruning_optimizer,
        pruning_student,
        [pruning_program],
        pruning_dates,
        state=state
    )

    assert pruning_student.completed_courses == original_completed
    assert pruning_dates == original_dates
    assert state.completed_courses == frozenset({"A"})
    assert state.semester_index == 0
    assert state.scheduled_semesters == ()

@pytest.fixture
def availability_optimizer() -> PlanOptimizer:
    """Create an optimizer with semester-specific courses."""
    catalog = CourseCatalog()

    course_a = create_test_course("A", 4)
    course_a.offered_semesters = ["Spring"]

    course_b = create_test_course("B", 4, ["A"])
    course_b.offered_semesters = ["Fall"]

    catalog.add_course(course_a)
    catalog.add_course(course_b)

    return PlanOptimizer(catalog)


@pytest.mark.parametrize(
    "completed_courses,semester_dates,expected",
    [
        (
            set(),
            [(2027, "Spring"), (2027, "Fall")],
            True
        ),
        (set(), [(2027, "Fall")], False),
        (set(), [(2027, "Spring")], False),
        ({"A"}, [(2027, "Fall")], True),
        ({"B"}, [], True),
        (set(), [], False)
    ]
)
def test_course_availability(
    completed_courses,
    semester_dates,
    expected,
    availability_optimizer,
    pruning_student
):
    """Verify availability of required courses and prerequisites."""
    pruning_student.completed_courses = completed_courses

    program = create_pruning_program({"B"})

    state = availability_optimizer._create_initial_state(
        pruning_student
    )

    result = (
        availability_optimizer._has_sufficient_course_availability(
            state,
            pruning_student,
            [program],
            semester_dates
        )
    )

    assert result is expected

@pytest.mark.parametrize(
    "completed_courses,semester_dates,expected",
    [
        (
            set(),
            [(2027, "Spring"), (2027, "Fall")],
            {"A", "B"}
        ),
        (
            set(),
            [(2027, "Fall"), (2028, "Spring")],
            {"A"}
        ),
        (
            {"A"},
            [(2027, "Fall")],
            {"A", "B"}
        ),
        ({"A"}, [], {"A"})
    ]
)
def test_reachable_courses(
    completed_courses,
    semester_dates,
    expected,
    availability_optimizer,
    pruning_student
):
    """Verify chronological course reachability."""
    pruning_student.completed_courses = completed_courses

    state = availability_optimizer._create_initial_state(
        pruning_student
    )

    result = availability_optimizer._get_reachable_courses(
        state,
        semester_dates
    )

    assert result == expected
    assert state.completed_courses == frozenset(completed_courses)

def test_reachable_courses_same_semester(
    pruning_optimizer,
    pruning_student
):
    """Verify prerequisites cannot be completed in the same term."""
    state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    result = pruning_optimizer._get_reachable_courses(
        state,
        [(2027, "Spring")]
    )

    assert result == {"A", "D"}

@pytest.mark.parametrize(
    "requirement,expected",
    [
        (
            RequiredCourseRequirement(
                requirement_id="REQ-001",
                name="Required Courses",
                required_courses={"A", "D"}
            ),
            True
        ),
        (
            RequiredCourseRequirement(
                requirement_id="REQ-002",
                name="Required Courses",
                required_courses={"C"}
            ),
            False
        ),
        (
            ElectiveRequirement(
                requirement_id="REQ-003",
                name="Electives",
                eligible_courses={"A", "B", "D"},
                min_courses=2
            ),
            True
        ),
        (
            ElectiveRequirement(
                requirement_id="REQ-004",
                name="Electives",
                eligible_courses={"A", "B", "D"},
                min_courses=3
            ),
            False
        ),
        (
            CreditRequirement(
                requirement_id="REQ-005",
                name="Required Credits",
                eligible_courses={"A", "B", "D"},
                min_credits=8
            ),
            True
        ),
        (
            CreditRequirement(
                requirement_id="REQ-006",
                name="Required Credits",
                eligible_courses={"A", "B", "D"},
                min_credits=12
            ),
            False
        )
    ]
)
def test_remaining_requirement_feasibility(
    requirement,
    expected,
    pruning_optimizer,
    pruning_student
):
    """Verify feasibility across supported requirement types."""
    program = DegreeProgram(
        program_id="FEASIBILITY",
        name="Feasibility Test Program",
        program_type=ProgramType.MAJOR
    )

    program.add_requirement(requirement)

    state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    result = (
        pruning_optimizer._can_satisfy_remaining_requirements(
            state,
            pruning_student,
            [program],
            [(2027, "Spring")]
        )
    )

    assert result is expected
    assert pruning_student.completed_courses == set()

def test_feasibility_cache_is_independent(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify cache statistics reset between optimization runs."""
    first_result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    second_result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert first_result.cache_misses > 0

    assert first_result.cache_hits == second_result.cache_hits
    assert first_result.cache_misses == second_result.cache_misses

    assert first_result.score == second_result.score
    assert first_result.states_explored == second_result.states_explored

def test_score_lower_bound(
    pruning_optimizer,
    pruning_student,
    pruning_program,
    pruning_dates
):
    """Verify the lower bound includes mandatory coursework."""
    state = pruning_optimizer._create_initial_state(
        pruning_student
    )

    preferences = OptimizationPreferences()

    result = pruning_optimizer._calculate_score_lower_bound(
        state,
        pruning_student,
        [pruning_program],
        pruning_dates,
        preferences
    )

    assert result == pytest.approx(10 / 23)

def test_lower_bound_does_not_exceed_optimal_score(
    search_optimizer,
    search_student,
    search_program,
    search_dates,
    search_preferences
):
    """Verify the lower bound does not exceed a known optimal score."""
    state = search_optimizer._create_initial_state(
        search_student
    )

    lower_bound = (
        search_optimizer._calculate_score_lower_bound(
            state,
            search_student,
            [search_program],
            search_dates,
            search_preferences
        )
    )

    result = run_test_search(
        search_optimizer,
        search_student,
        search_program,
        search_dates,
        search_preferences
    )

    assert result.is_optimal
    assert result.score is not None

    optimal_score = result.score.calculate_weighted_score(
        search_preferences
    )

    assert lower_bound <= optimal_score

def test_branch_and_bound_prunes_suboptimal_branches(
    preference_optimizer,
    preference_student,
    preference_program,
    monkeypatch
):
    """Verify branch-and-bound reduces unnecessary exploration."""
    preferences = OptimizationPreferences(
        early_graduation_weight=5,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    optimized_result = preference_optimizer.optimize_plan(
        plan_id="BOUNDED",
        student=preference_student,
        programs=[preference_program],
        start_year=2027,
        start_semester="Spring",
        preferences=preferences
    )

    # Disable score-based pruning to establish a baseline.
    monkeypatch.setattr(
        preference_optimizer,
        "_calculate_score_lower_bound",
        lambda *args, **kwargs: 0.0
    )

    baseline_result = preference_optimizer.optimize_plan(
        plan_id="UNBOUNDED",
        student=preference_student,
        programs=[preference_program],
        start_year=2027,
        start_semester="Spring",
        preferences=preferences
    )

    assert optimized_result.is_optimal
    assert baseline_result.is_optimal

    assert optimized_result.score is not None
    assert baseline_result.score is not None

    assert (
        optimized_result.score.calculate_weighted_score(preferences)
        == pytest.approx(
            baseline_result.score.calculate_weighted_score(preferences)
        )
    )

    assert (
        optimized_result.states_explored
        < baseline_result.states_explored
    )