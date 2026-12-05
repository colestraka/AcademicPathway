"""Tests for academic plan optimization penalty calculations."""

import pytest

from algorithms.plan_scorer import PlanScorer

from models.academic_plan import AcademicPlan
from models.semester_plan import SemesterPlan

from models.course import Course

from models.course_catalog import CourseCatalog

from models.plan_score import PlanScore
from models.optimization_preferences import OptimizationPreferences

# Semester index tests

@pytest.mark.parametrize(
    "year, semester, expected",
    [
        (2027, "Spring", 4054),
        (2027, "Fall", 4055),
        (2028, "Spring", 4056),
        (2028, "Fall", 4057),
        (2029, "Spring", 4058),
        (2029, "Fall", 4059)
    ]
)
def test_get_semester_index(year, semester, expected):
    """Verify that semester indices are calculated correctly."""
    assert PlanScorer._get_semester_index(
        year, semester
    ) == expected


@pytest.mark.parametrize(
    "semester",
    ["spring", "SPRING", " Spring ", "sPrInG"]
)
def test_semester_index_normalization(semester):
    """Verify that semester names are normalized."""
    assert PlanScorer._get_semester_index(
        2027, semester
    ) == 4054


@pytest.mark.parametrize("year", [0, -1, -2027])
def test_semester_index_invalid_year(year):
    """Verify that nonpositive years are rejected."""
    with pytest.raises(ValueError):
        PlanScorer._get_semester_index(year, "Spring")


@pytest.mark.parametrize(
    "semester",
    ["Summer", "Winter", "", "Invalid"]
)
def test_semester_index_invalid_semester(semester):
    """Verify that unsupported semesters are rejected."""
    with pytest.raises(ValueError):
        PlanScorer._get_semester_index(2027, semester)


def test_semester_index_consecutive_semesters():
    """Verify that consecutive semesters differ by one."""
    spring = PlanScorer._get_semester_index(2027, "Spring")
    fall = PlanScorer._get_semester_index(2027, "Fall")
    next_spring = PlanScorer._get_semester_index(2028, "Spring")

    assert fall - spring == 1
    assert next_spring - fall == 1


# Semester count tests

@pytest.mark.parametrize(
    "start_year, start_semester, end_year, end_semester, expected",
    [
        (2027, "Spring", 2027, "Spring", 1),
        (2027, "Fall", 2027, "Fall", 1),
        (2027, "Spring", 2027, "Fall", 2),
        (2027, "Fall", 2028, "Spring", 2),
        (2027, "Spring", 2028, "Spring", 3),
        (2027, "Fall", 2029, "Spring", 4),
        (2027, "Spring", 2029, "Fall", 6),
        (2020, "Spring", 2030, "Fall", 22)
    ]
)
def test_calculate_semester_count(
    start_year,
    start_semester,
    end_year,
    end_semester,
    expected
):
    """Verify inclusive semester counts across different dates."""
    result = PlanScorer._calculate_semester_count(
        start_year,
        start_semester,
        end_year,
        end_semester
    )

    assert result == expected


@pytest.mark.parametrize(
    "start_year, start_semester, end_year, end_semester",
    [
        (2027, "Fall", 2027, "Spring"),
        (2028, "Spring", 2027, "Fall"),
        (2029, "Fall", 2027, "Spring")
    ]
)
def test_semester_count_reversed_dates(
    start_year,
    start_semester,
    end_year,
    end_semester
):
    """Verify that reversed chronological dates are rejected."""
    with pytest.raises(ValueError):
        PlanScorer._calculate_semester_count(
            start_year,
            start_semester,
            end_year,
            end_semester
        )


@pytest.mark.parametrize(
    "start_year, start_semester, end_year, end_semester",
    [
        (0, "Spring", 2027, "Fall"),
        (2027, "Spring", 0, "Fall"),
        (2027, "Summer", 2028, "Spring"),
        (2027, "Spring", 2028, "Winter")
    ]
)
def test_semester_count_invalid_dates(
    start_year,
    start_semester,
    end_year,
    end_semester
):
    """Verify that invalid dates are rejected."""
    with pytest.raises(ValueError):
        PlanScorer._calculate_semester_count(
            start_year,
            start_semester,
            end_year,
            end_semester
        )


def test_semester_count_normalization():
    """Verify that semester names are normalized during counting."""
    result = PlanScorer._calculate_semester_count(
        2027, " spring ",
        2028, "FALL"
    )

    assert result == 4


def test_semester_count_large_date_range():
    """Verify semester counting across a large date range."""
    result = PlanScorer._calculate_semester_count(
        1, "Spring",
        10000, "Fall"
    )

    assert result == 20000

@pytest.fixture
def scorer():
    """Create a plan scorer."""
    return PlanScorer()


@pytest.fixture
def scoring_student(planning_student):
    """Create a student with six available planning semesters."""
    planning_student.graduation_year = 2029
    planning_student.graduation_semester = "Fall"

    return planning_student


@pytest.fixture
def scoring_plan(scoring_student):
    """Create an empty academic plan for scoring tests."""
    return AcademicPlan(
        plan_id="SCORE-001",
        student_id=scoring_student.student_id
    )

# Early graduation penalty tests

@pytest.mark.parametrize(
    "year, semester, expected",
    [
        (2027, "Spring", 1 / 6),
        (2027, "Fall", 2 / 6),
        (2028, "Spring", 3 / 6),
        (2028, "Fall", 4 / 6),
        (2029, "Spring", 5 / 6),
        (2029, "Fall", 1.0)
    ]
)
def test_early_graduation_penalty(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester,
    expected
):
    """Verify penalties for different completion dates."""
    scoring_plan.add_semester(
        SemesterPlan(year, semester, 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == pytest.approx(expected)


def test_early_graduation_empty_plan(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that an empty plan receives no timing penalty."""
    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == 0.0


def test_early_graduation_after_deadline(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that penalties are capped at one."""
    scoring_plan.add_semester(
        SemesterPlan(2030, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == 1.0


def test_early_graduation_with_semester_gaps(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that omitted semesters count toward elapsed time."""
    scoring_plan.add_semester(
        SemesterPlan(2027, "Spring", 0.0, 18.0)
    )

    scoring_plan.add_semester(
        SemesterPlan(2028, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == pytest.approx(3 / 6)


def test_early_graduation_delayed_start(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that time before the first scheduled semester counts."""
    scoring_plan.add_semester(
        SemesterPlan(2028, "Fall", 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == pytest.approx(4 / 6)


def test_early_graduation_plan_before_start(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that semesters before the planning start are rejected."""
    scoring_plan.add_semester(
        SemesterPlan(2026, "Fall", 0.0, 18.0)
    )

    with pytest.raises(ValueError):
        scorer._calculate_early_graduation_penalty(
            scoring_plan,
            scoring_student,
            2027,
            "Spring"
        )


def test_early_graduation_invalid_deadline(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that planning cannot begin after graduation."""
    with pytest.raises(ValueError):
        scorer._calculate_early_graduation_penalty(
            scoring_plan,
            scoring_student,
            2030,
            "Spring"
        )


@pytest.mark.parametrize(
    "year, semester",
    [
        (0, "Spring"),
        (-1, "Fall"),
        (2027, "Summer"),
        (2027, "")
    ]
)
def test_early_graduation_invalid_start(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester
):
    """Verify that invalid planning start dates are rejected."""
    with pytest.raises(ValueError):
        scorer._calculate_early_graduation_penalty(
            scoring_plan,
            scoring_student,
            year,
            semester
        )


def test_early_graduation_single_available_semester(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify scoring when only one semester is available."""
    scoring_plan.add_semester(
        SemesterPlan(2029, "Fall", 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2029,
        "Fall"
    )

    assert result == 1.0


def test_early_graduation_normalized_start(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that planning start names are normalized."""
    scoring_plan.add_semester(
        SemesterPlan(2027, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        " spring "
    )

    assert result == pytest.approx(1 / 6)


def test_early_graduation_earlier_plan_preferred(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that earlier completion produces a lower penalty."""
    scoring_plan.add_semester(
        SemesterPlan(2027, "Fall", 0.0, 18.0)
    )

    earlier_penalty = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    scoring_plan.add_semester(
        SemesterPlan(2028, "Fall", 0.0, 18.0)
    )

    later_penalty = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert earlier_penalty < later_penalty

def populate_plan_with_credit_loads(
    plan: AcademicPlan,
    credit_loads: list[float]
) -> None:
    """Populate an academic plan with specified semester credit loads.

    Args:
        plan: Academic plan to populate.
        credit_loads: Total credits for each consecutive semester.
    """
    year = 2027
    semester = "Spring"

    for index, credits in enumerate(credit_loads):
        semester_plan = SemesterPlan(
            year=year,
            semester=semester,
            min_credits=0.0,
            max_credits=max(18.0, credits)
        )

        # Leave zero-credit semesters empty.
        if credits > 0:
            course = Course(
                course_id=f"TEST-{index}",
                name=f"Test Course {index}",
                credits=credits,
                prerequisites=[],
                requirements=[],
                offered_semesters=["Spring", "Fall"]
            )

            semester_plan.add_course(course)

        plan.add_semester(semester_plan)

        if semester == "Spring":
            semester = "Fall"
        else:
            semester = "Spring"
            year += 1

# Workload balance penalty tests

@pytest.mark.parametrize(
    "credit_loads",
    [
        [4, 4],
        [8, 8, 8],
        [12, 12, 12, 12],
        [18, 18, 18, 18],
        [0, 0, 0]
    ]
)
def test_workload_balance_equal_loads(
    scorer,
    scoring_student,
    scoring_plan,
    credit_loads
):
    """Verify that equal workloads receive no balance penalty."""
    populate_plan_with_credit_loads(
        scoring_plan,
        credit_loads
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == 0.0


@pytest.mark.parametrize(
    "credit_loads, expected",
    [
        ([8, 16], 8 / 18),
        ([8, 16, 8, 16], 8 / 18),
        ([10, 14, 10, 14], 4 / 18),
        ([12, 16], 4 / 18),
        ([0, 18], 1.0),
        ([0, 18, 0, 18], 1.0),
        ([6, 12, 18], 2 * (24 ** 0.5) / 18)
    ]
)
def test_workload_balance_unequal_loads(
    scorer,
    scoring_student,
    scoring_plan,
    credit_loads,
    expected
):
    """Verify normalized penalties for unequal workloads."""
    populate_plan_with_credit_loads(
        scoring_plan,
        credit_loads
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(expected)


def test_workload_balance_empty_plan(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that an empty plan receives no balance penalty."""
    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == 0.0


@pytest.mark.parametrize("credits", [0, 4, 12, 18])
def test_workload_balance_single_semester(
    scorer,
    scoring_student,
    scoring_plan,
    credits
):
    """Verify that a single semester receives no balance penalty."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [credits]
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == 0.0


@pytest.mark.parametrize(
    "max_credits",
    [0, -1, -18, float("inf"), float("-inf"), float("nan")]
)
def test_workload_balance_invalid_maximum(
    scorer,
    scoring_student,
    scoring_plan,
    max_credits
):
    """Verify that invalid maximum credit limits are rejected."""
    scoring_student.max_credits_per_semester = max_credits

    with pytest.raises(ValueError):
        scorer._calculate_workload_balance_penalty(
            scoring_plan,
            scoring_student
        )


def test_workload_balance_custom_maximum(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify normalization using a custom maximum credit limit."""
    scoring_student.max_credits_per_semester = 20.0

    populate_plan_with_credit_loads(
        scoring_plan,
        [8, 16]
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(0.4)


def test_workload_balance_penalty_capped(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that excessive variation is capped at one."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [0, 36]
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == 1.0


def test_workload_balance_includes_empty_semesters(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that explicitly scheduled empty semesters are included."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [12, 0, 12, 0]
    )

    result = scorer._calculate_workload_balance_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(12 / 18)


def test_workload_balance_order_independent(
    scorer,
    scoring_student
):
    """Verify that semester order does not affect workload variation."""
    first_plan = AcademicPlan(
        "PLAN-1",
        scoring_student.student_id
    )

    second_plan = AcademicPlan(
        "PLAN-2",
        scoring_student.student_id
    )

    populate_plan_with_credit_loads(
        first_plan,
        [8, 16, 12, 4]
    )

    populate_plan_with_credit_loads(
        second_plan,
        [16, 4, 8, 12]
    )

    first_penalty = scorer._calculate_workload_balance_penalty(
        first_plan,
        scoring_student
    )

    second_penalty = scorer._calculate_workload_balance_penalty(
        second_plan,
        scoring_student
    )

    assert first_penalty == pytest.approx(second_penalty)


def test_workload_balance_prefers_balanced_plan(
    scorer,
    scoring_student
):
    """Verify that balanced plans receive lower penalties."""
    balanced_plan = AcademicPlan(
        "BALANCED",
        scoring_student.student_id
    )

    unbalanced_plan = AcademicPlan(
        "UNBALANCED",
        scoring_student.student_id
    )

    populate_plan_with_credit_loads(
        balanced_plan,
        [12, 12, 12, 12]
    )

    populate_plan_with_credit_loads(
        unbalanced_plan,
        [8, 16, 8, 16]
    )

    balanced_penalty = scorer._calculate_workload_balance_penalty(
        balanced_plan,
        scoring_student
    )

    unbalanced_penalty = scorer._calculate_workload_balance_penalty(
        unbalanced_plan,
        scoring_student
    )

    assert balanced_penalty < unbalanced_penalty

def populate_plan_with_courses(
    plan: AcademicPlan,
    catalog: CourseCatalog,
    course_ids: list[str],
    year: int = 2027,
    semester: str = "Spring"
) -> None:
    """Populate an academic plan with specified catalog courses.

    Args:
        plan: Academic plan to populate.
        catalog: Catalog containing the requested courses.
        course_ids: IDs of courses to schedule.
        year: Calendar year of the semester.
        semester: Semester in which to schedule the courses.

    Raises:
        ValueError: If a requested course does not exist.
    """
    semester_plan = SemesterPlan(
        year=year,
        semester=semester,
        min_credits=0.0,
        max_credits=100.0
    )

    for course_id in course_ids:
        course = catalog.get_course(course_id)

        if course is None:
            raise ValueError(
                f"Course {course_id} does not exist in catalog."
            )

        semester_plan.add_course(course)

    plan.add_semester(semester_plan)

# Unnecessary courses penalty tests

@pytest.mark.parametrize(
    "course_ids, expected",
    [
        ([], 0.0),
        (["MCS-101"], 0.25),
        (["MCS-101", "MCS-102"], 0.5),
        (["MCS-101", "MCS-102", "MCS-201"], 0.75)
    ]
)
def test_unnecessary_courses_penalty(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog,
    course_ids,
    expected
):
    """Verify penalties for different numbers of planned courses."""
    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        course_ids
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == pytest.approx(expected)


def test_unnecessary_courses_all_remaining(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that scheduling every remaining course returns one."""
    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-101", "MCS-102", "MCS-201"]
    )

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-301"],
        semester="Fall"
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == 1.0


def test_unnecessary_courses_empty_plan(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that an empty plan receives no course penalty."""
    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == 0.0


def test_unnecessary_courses_completed_courses(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that completed courses reduce the remaining catalog."""
    scoring_student.completed_courses = {
        "MCS-101",
        "MCS-102"
    }

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-201"]
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == pytest.approx(0.5)


def test_unnecessary_courses_completed_course_in_plan(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that previously completed courses are not counted."""
    scoring_student.completed_courses = {"MCS-101"}

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-101", "MCS-102"]
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == pytest.approx(1 / 3)


def test_unnecessary_courses_duplicate_course(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that duplicate planned courses are counted once."""
    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-101"]
    )

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-101"],
        semester="Fall"
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == pytest.approx(0.25)


def test_unnecessary_courses_unknown_course(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that unknown planned courses are rejected."""
    unknown_course = Course(
        course_id="UNKNOWN-101",
        name="Unknown Course",
        credits=4.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Spring", "Fall"]
    )

    semester_plan = SemesterPlan(
        2027,
        "Spring",
        0.0,
        18.0
    )

    semester_plan.add_course(unknown_course)
    scoring_plan.add_semester(semester_plan)

    with pytest.raises(ValueError, match="unknown courses"):
        scorer._calculate_unnecessary_courses_penalty(
            scoring_plan,
            scoring_student,
            requirement_catalog
        )


def test_unnecessary_courses_all_completed(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that no remaining coursework produces zero penalty."""
    scoring_student.completed_courses = {
        course.course_id
        for course in requirement_catalog.get_all_courses()
    }

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == 0.0


def test_unnecessary_courses_empty_catalog(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify scoring when the catalog contains no courses."""
    empty_catalog = CourseCatalog()

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        empty_catalog
    )

    assert result == 0.0


def test_unnecessary_courses_external_completed_course(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that completed courses outside the catalog are ignored."""
    scoring_student.completed_courses = {"EXTERNAL-101"}

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-101"]
    )

    result = scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert result == pytest.approx(0.25)


def test_unnecessary_courses_prefers_fewer_courses(
    scorer,
    scoring_student,
    requirement_catalog
):
    """Verify that fewer planned courses receive a lower penalty."""
    smaller_plan = AcademicPlan(
        "SMALLER",
        scoring_student.student_id
    )

    larger_plan = AcademicPlan(
        "LARGER",
        scoring_student.student_id
    )

    populate_plan_with_courses(
        smaller_plan,
        requirement_catalog,
        ["MCS-101"]
    )

    populate_plan_with_courses(
        larger_plan,
        requirement_catalog,
        ["MCS-101", "MCS-102", "MCS-201"]
    )

    smaller_penalty = scorer._calculate_unnecessary_courses_penalty(
        smaller_plan,
        scoring_student,
        requirement_catalog
    )

    larger_penalty = scorer._calculate_unnecessary_courses_penalty(
        larger_plan,
        scoring_student,
        requirement_catalog
    )

    assert smaller_penalty < larger_penalty


def test_unnecessary_courses_does_not_modify_student(
    scorer,
    scoring_student,
    scoring_plan,
    requirement_catalog
):
    """Verify that scoring does not modify completed courses."""
    scoring_student.completed_courses = {"MCS-101"}
    original_courses = scoring_student.completed_courses.copy()

    populate_plan_with_courses(
        scoring_plan,
        requirement_catalog,
        ["MCS-102"]
    )

    scorer._calculate_unnecessary_courses_penalty(
        scoring_plan,
        scoring_student,
        requirement_catalog
    )

    assert scoring_student.completed_courses == original_courses

@pytest.fixture
def mixed_credit_catalog():
    """Create a catalog containing courses with varying credit values."""
    catalog = CourseCatalog()

    course_data = [
        ("CS-101", "Introduction to Programming", 4.0),
        ("CS-102", "Data Structures", 4.0),
        ("MUS-101", "Music Theory", 2.0),
        ("MUS-362", "Clarinet Lessons", 1.0),
        ("REL-101", "Introduction to Religion", 4.0),
        ("MUS-303", "Piano Proficiency", 0.5),
        ("SEM-101", "Academic Seminar", 0.0)
    ]

    for course_id, name, credits in course_data:
        catalog.add_course(
            Course(
                course_id=course_id,
                name=name,
                credits=credits,
                prerequisites=[],
                requirements=[],
                offered_semesters=["Spring", "Fall"]
            )
        )

    return catalog

# Total credit calculation tests

@pytest.mark.parametrize(
    "course_ids, expected",
    [
        (set(), 0.0),
        ({"CS-101"}, 4.0),
        ({"MUS-362"}, 1.0),
        ({"MUS-303"}, 0.5),
        ({"SEM-101"}, 0.0),
        ({"CS-101", "CS-102"}, 8.0),
        ({"CS-101", "MUS-101", "MUS-362"}, 7.0),
        ({"MUS-303", "MUS-362"}, 1.5)
    ]
)
def test_calculate_total_credits(
    scorer,
    mixed_credit_catalog,
    course_ids,
    expected
):
    """Verify total credits for different course combinations."""
    result = scorer._calculate_total_credits(
        course_ids,
        mixed_credit_catalog
    )

    assert result == pytest.approx(expected)


def test_calculate_total_credits_all_courses(
    scorer,
    mixed_credit_catalog
):
    """Verify the combined credits of every catalog course."""
    course_ids = {
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
    }

    result = scorer._calculate_total_credits(
        course_ids,
        mixed_credit_catalog
    )

    assert result == pytest.approx(15.5)


def test_calculate_total_credits_unknown_course(
    scorer,
    mixed_credit_catalog
):
    """Verify that unknown courses are rejected."""
    with pytest.raises(ValueError, match="does not exist"):
        scorer._calculate_total_credits(
            {"UNKNOWN-101"},
            mixed_credit_catalog
        )


@pytest.mark.parametrize(
    "credits",
    [
        -1.0,
        -4.0,
        float("inf"),
        float("-inf"),
        float("nan")
    ]
)
def test_calculate_total_credits_invalid_value(
    scorer,
    credits
):
    """Verify that invalid course credit values are rejected."""
    catalog = CourseCatalog()

    catalog.add_course(
        Course(
            course_id="INVALID-101",
            name="Invalid Course",
            credits=credits,
            prerequisites=[],
            requirements=[],
            offered_semesters=["Spring", "Fall"]
        )
    )

    with pytest.raises(ValueError, match="invalid credits"):
        scorer._calculate_total_credits(
            {"INVALID-101"},
            catalog
        )

# Unnecessary credits penalty tests

@pytest.mark.parametrize(
    "course_ids, expected",
    [
        ([], 0.0),
        (["CS-101"], 4 / 15.5),
        (["MUS-101"], 2 / 15.5),
        (["MUS-362"], 1 / 15.5),
        (["MUS-303"], 0.5 / 15.5),
        (["SEM-101"], 0.0),
        (["CS-101", "CS-102"], 8 / 15.5),
        (["CS-101", "MUS-101", "MUS-362"], 7 / 15.5)
    ]
)
def test_unnecessary_credits_penalty(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog,
    course_ids,
    expected
):
    """Verify penalties for different planned credit totals."""
    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        course_ids
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == pytest.approx(expected)


def test_unnecessary_credits_all_remaining(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that scheduling all remaining credits returns one."""
    course_ids = [
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
    ]

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        course_ids
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == 1.0


def test_unnecessary_credits_empty_plan(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that an empty plan receives no credit penalty."""
    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == 0.0


def test_unnecessary_credits_completed_courses(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that completed credits reduce the denominator."""
    scoring_student.completed_courses = {
        "CS-101",
        "CS-102"
    }

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["MUS-101"]
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == pytest.approx(2 / 7.5)


def test_unnecessary_credits_completed_course_in_plan(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that previously completed credits are not counted."""
    scoring_student.completed_courses = {"CS-101"}

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["CS-101", "MUS-101"]
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == pytest.approx(2 / 11.5)


def test_unnecessary_credits_duplicate_course(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that duplicate courses contribute credits only once."""
    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["CS-101"]
    )

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["CS-101"],
        semester="Fall"
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == pytest.approx(4 / 15.5)


def test_unnecessary_credits_all_completed(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify scoring when all catalog courses are completed."""
    scoring_student.completed_courses = {
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
    }

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == 0.0


def test_unnecessary_credits_empty_catalog(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify scoring when no catalog courses exist."""
    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        CourseCatalog()
    )

    assert result == 0.0


def test_unnecessary_credits_zero_remaining_credits(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify scoring when only zero-credit courses remain."""
    scoring_student.completed_courses = {
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
        if course.credits > 0
    }

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["SEM-101"]
    )

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == 0.0


def test_unnecessary_credits_unknown_course(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that unknown planned courses are rejected."""
    unknown_course = Course(
        course_id="UNKNOWN-101",
        name="Unknown Course",
        credits=4.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Spring", "Fall"]
    )

    semester_plan = SemesterPlan(
        2027, "Spring", 0.0, 18.0
    )

    semester_plan.add_course(unknown_course)
    scoring_plan.add_semester(semester_plan)

    with pytest.raises(ValueError, match="unknown courses"):
        scorer._calculate_unnecessary_credits_penalty(
            scoring_plan,
            scoring_student,
            mixed_credit_catalog
        )


def test_unnecessary_credits_uses_catalog_values(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that catalog credits override planned course values."""
    modified_course = Course(
        course_id="CS-101",
        name="Introduction to Programming",
        credits=1.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Spring", "Fall"]
    )

    semester_plan = SemesterPlan(
        2027, "Spring", 0.0, 18.0
    )

    semester_plan.add_course(modified_course)
    scoring_plan.add_semester(semester_plan)

    result = scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert result == pytest.approx(4 / 15.5)


def test_unnecessary_credits_prefers_fewer_credits(
    scorer,
    scoring_student,
    mixed_credit_catalog
):
    """Verify that fewer credits produce a lower penalty."""
    lighter_plan = AcademicPlan(
        "LIGHTER",
        scoring_student.student_id
    )

    heavier_plan = AcademicPlan(
        "HEAVIER",
        scoring_student.student_id
    )

    populate_plan_with_courses(
        lighter_plan,
        mixed_credit_catalog,
        ["MUS-101", "MUS-362"]
    )

    populate_plan_with_courses(
        heavier_plan,
        mixed_credit_catalog,
        ["CS-101", "CS-102"]
    )

    lighter_penalty = scorer._calculate_unnecessary_credits_penalty(
        lighter_plan,
        scoring_student,
        mixed_credit_catalog
    )

    heavier_penalty = scorer._calculate_unnecessary_credits_penalty(
        heavier_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert lighter_penalty < heavier_penalty


def test_unnecessary_credits_does_not_modify_student(
    scorer,
    scoring_student,
    scoring_plan,
    mixed_credit_catalog
):
    """Verify that scoring does not modify completed courses."""
    scoring_student.completed_courses = {"CS-101"}
    original_courses = scoring_student.completed_courses.copy()

    populate_plan_with_courses(
        scoring_plan,
        mixed_credit_catalog,
        ["MUS-101"]
    )

    scorer._calculate_unnecessary_credits_penalty(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog
    )

    assert scoring_student.completed_courses == original_courses

# Heavy workload penalty tests

@pytest.mark.parametrize(
    "credit_loads, expected",
    [
        ([0, 0], 0.0),
        ([6, 6], (6 / 18) ** 2),
        ([9, 9], 0.25),
        ([12, 12], (12 / 18) ** 2),
        ([15, 15], (15 / 18) ** 2),
        ([18, 18], 1.0),
        ([18, 18, 18, 18], 1.0)
    ]
)
def test_heavy_workload_equal_loads(
    scorer,
    scoring_student,
    scoring_plan,
    credit_loads,
    expected
):
    """Verify penalties for equally distributed credit loads."""
    populate_plan_with_credit_loads(
        scoring_plan,
        credit_loads
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "credit_loads, expected",
    [
        ([0, 18], 0.5),
        ([9, 18], 0.625),
        ([6, 12], 5 / 18),
        ([12, 15, 18], 77 / 108),
        ([0, 9, 18], 5 / 12),
        ([6, 12, 18], 14 / 27)
    ]
)
def test_heavy_workload_unequal_loads(
    scorer,
    scoring_student,
    scoring_plan,
    credit_loads,
    expected
):
    """Verify penalties for differently distributed credit loads."""
    populate_plan_with_credit_loads(
        scoring_plan,
        credit_loads
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(expected)

def test_heavy_workload_empty_plan(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that an empty plan receives no workload penalty."""
    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == 0.0


@pytest.mark.parametrize(
    "credits, expected",
    [
        (0.0, 0.0),
        (9.0, 0.25),
        (12.0, (12 / 18) ** 2),
        (18.0, 1.0)
    ]
)
def test_heavy_workload_single_semester(
    scorer,
    scoring_student,
    scoring_plan,
    credits,
    expected
):
    """Verify workload penalties for single-semester plans."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [credits]
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(expected)


def test_heavy_workload_fractional_credits(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that fractional credit values are supported."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [12.5, 15.5]
    )

    expected = (
        (12.5 / 18) ** 2 +
        (15.5 / 18) ** 2
    ) / 2

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "max_credits",
    [
        0.0,
        -1.0,
        -18.0,
        float("inf"),
        float("-inf"),
        float("nan")
    ]
)
def test_heavy_workload_invalid_maximum(
    scorer,
    scoring_student,
    scoring_plan,
    max_credits
):
    """Verify that invalid maximum credit values are rejected."""
    scoring_student.max_credits_per_semester = max_credits

    with pytest.raises(
        ValueError,
        match="Maximum semester credits"
    ):
        scorer._calculate_heavy_workload_penalty(
            scoring_plan,
            scoring_student
        )


@pytest.mark.parametrize(
    "credits",
    [
        -1.0,
        -12.0,
        float("inf"),
        float("-inf"),
        float("nan")
    ]
)
def test_heavy_workload_invalid_semester_credits(
    scorer,
    scoring_student,
    scoring_plan,
    monkeypatch,
    credits
):
    """Verify that invalid semester credit totals are rejected."""
    semester_plan = SemesterPlan(
        year=2027,
        semester="Spring",
        min_credits=0.0,
        max_credits=18.0
    )

    monkeypatch.setattr(
        semester_plan,
        "get_total_credits",
        lambda: credits
    )

    scoring_plan.add_semester(semester_plan)

    with pytest.raises(
        ValueError,
        match="Semester credits"
    ):
        scorer._calculate_heavy_workload_penalty(
            scoring_plan,
            scoring_student
        )


def test_heavy_workload_custom_maximum(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify scoring with a custom maximum credit limit."""
    scoring_student.max_credits_per_semester = 20.0

    populate_plan_with_credit_loads(
        scoring_plan,
        [10, 20]
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(0.625)


def test_heavy_workload_caps_utilization(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that individual utilization cannot exceed one."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [36, 9]
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(0.625)


def test_heavy_workload_includes_empty_semesters(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that explicitly empty semesters are included."""
    populate_plan_with_credit_loads(
        scoring_plan,
        [18, 0, 18, 0]
    )

    result = scorer._calculate_heavy_workload_penalty(
        scoring_plan,
        scoring_student
    )

    assert result == pytest.approx(0.5)

def test_heavy_workload_prefers_lighter_loads(
    scorer,
    scoring_student
):
    """Verify that lighter workloads receive smaller penalties."""
    lighter_plan = AcademicPlan(
        "LIGHTER",
        scoring_student.student_id
    )

    heavier_plan = AcademicPlan(
        "HEAVIER",
        scoring_student.student_id
    )

    populate_plan_with_credit_loads(
        lighter_plan,
        [12, 12]
    )

    populate_plan_with_credit_loads(
        heavier_plan,
        [18, 18]
    )

    lighter_penalty = scorer._calculate_heavy_workload_penalty(
        lighter_plan,
        scoring_student
    )

    heavier_penalty = scorer._calculate_heavy_workload_penalty(
        heavier_plan,
        scoring_student
    )

    assert lighter_penalty < heavier_penalty


def test_heavy_workload_prefers_distributed_credits(
    scorer,
    scoring_student
):
    """Verify that evenly distributed credits reduce the penalty."""
    balanced_plan = AcademicPlan(
        "BALANCED",
        scoring_student.student_id
    )

    unbalanced_plan = AcademicPlan(
        "UNBALANCED",
        scoring_student.student_id
    )

    populate_plan_with_credit_loads(
        balanced_plan,
        [12, 12]
    )

    populate_plan_with_credit_loads(
        unbalanced_plan,
        [6, 18]
    )

    balanced_penalty = scorer._calculate_heavy_workload_penalty(
        balanced_plan,
        scoring_student
    )

    unbalanced_penalty = scorer._calculate_heavy_workload_penalty(
        unbalanced_plan,
        scoring_student
    )

    assert balanced_penalty < unbalanced_penalty


def test_heavy_workload_order_independence(
    scorer,
    scoring_student
):
    """Verify that semester order does not affect the penalty."""
    first_plan = AcademicPlan(
        "FIRST",
        scoring_student.student_id
    )

    second_plan = AcademicPlan(
        "SECOND",
        scoring_student.student_id
    )

    populate_plan_with_credit_loads(
        first_plan,
        [6, 12, 18]
    )

    populate_plan_with_credit_loads(
        second_plan,
        [18, 6, 12]
    )

    first_penalty = scorer._calculate_heavy_workload_penalty(
        first_plan,
        scoring_student
    )

    second_penalty = scorer._calculate_heavy_workload_penalty(
        second_plan,
        scoring_student
    )

    assert first_penalty == pytest.approx(second_penalty)

# Graduation date penalty tests

@pytest.mark.parametrize(
    "year, semester, expected",
    [
        (2027, "Spring", 5 / 6),
        (2027, "Fall", 4 / 6),
        (2028, "Spring", 3 / 6),
        (2028, "Fall", 2 / 6),
        (2029, "Spring", 1 / 6),
        (2029, "Fall", 0.0),
        (2030, "Spring", 1 / 6),
        (2030, "Fall", 2 / 6)
    ]
)
def test_graduation_date_penalty(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester,
    expected
):
    """Verify penalties for different graduation dates."""
    semester_plan = SemesterPlan(
        year=year,
        semester=semester,
        min_credits=0.0,
        max_credits=18.0
    )

    scoring_plan.add_semester(semester_plan)

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == pytest.approx(expected)

def test_graduation_date_empty_plan(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify the graduation penalty for an empty plan."""
    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == 1.0


def test_graduation_date_caps_penalty(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that the graduation penalty cannot exceed one."""
    scoring_plan.add_semester(
        SemesterPlan(2040, "Fall", 0.0, 18.0)
    )

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == 1.0


def test_graduation_date_before_planning_start(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that plans beginning too early are rejected."""
    scoring_plan.add_semester(
        SemesterPlan(2026, "Fall", 0.0, 18.0)
    )

    with pytest.raises(
        ValueError,
        match="before the planning start date"
    ):
        scorer._calculate_graduation_date_penalty(
            scoring_plan,
            scoring_student,
            2027,
            "Spring"
        )


@pytest.mark.parametrize(
    "year, semester",
    [
        (0, "Spring"),
        (-1, "Fall"),
        (2027, "Summer"),
        (2027, "Winter"),
        (2027, ""),
        (2030, "Spring")
    ]
)
def test_graduation_date_invalid_start(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester
):
    """Verify that invalid planning start dates are rejected."""
    with pytest.raises(ValueError):
        scorer._calculate_graduation_date_penalty(
            scoring_plan,
            scoring_student,
            year,
            semester
        )


@pytest.mark.parametrize(
    "year, semester",
    [
        (0, "Fall"),
        (-1, "Spring"),
        (2029, "Summer"),
        (2029, ""),
        (2026, "Fall")
    ]
)
def test_graduation_date_invalid_deadline(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester
):
    """Verify that invalid graduation deadlines are rejected."""
    scoring_student.graduation_year = year
    scoring_student.graduation_semester = semester

    with pytest.raises(ValueError):
        scorer._calculate_graduation_date_penalty(
            scoring_plan,
            scoring_student,
            2027,
            "Spring"
        )


def test_graduation_date_single_available_semester(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify scoring when only one semester is available."""
    scoring_student.graduation_year = 2027
    scoring_student.graduation_semester = "Spring"

    scoring_plan.add_semester(
        SemesterPlan(2027, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == 0.0


def test_graduation_date_normalizes_start_semester(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that semester capitalization and spacing are normalized."""
    scoring_plan.add_semester(
        SemesterPlan(2029, "Fall", 0.0, 18.0)
    )

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        " spring "
    )

    assert result == 0.0

def test_graduation_date_uses_last_semester(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify that scoring uses the final chronological semester."""
    scoring_plan.add_semester(
        SemesterPlan(2028, "Fall", 0.0, 18.0)
    )

    scoring_plan.add_semester(
        SemesterPlan(2027, "Spring", 0.0, 18.0)
    )

    scoring_plan.add_semester(
        SemesterPlan(2028, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert result == pytest.approx(2 / 6)


def test_graduation_date_different_planning_start(
    scorer,
    scoring_student,
    scoring_plan
):
    """Verify normalization using a different planning timeline."""
    scoring_plan.add_semester(
        SemesterPlan(2029, "Spring", 0.0, 18.0)
    )

    result = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2028,
        "Spring"
    )

    assert result == pytest.approx(1 / 4)


def test_graduation_date_symmetric_distance(
    scorer,
    scoring_student
):
    """Verify equal penalties for equally distant graduation dates."""
    earlier_plan = AcademicPlan(
        "EARLIER",
        scoring_student.student_id
    )

    later_plan = AcademicPlan(
        "LATER",
        scoring_student.student_id
    )

    earlier_plan.add_semester(
        SemesterPlan(2029, "Spring", 0.0, 18.0)
    )

    later_plan.add_semester(
        SemesterPlan(2030, "Spring", 0.0, 18.0)
    )

    earlier_penalty = scorer._calculate_graduation_date_penalty(
        earlier_plan,
        scoring_student,
        2027,
        "Spring"
    )

    later_penalty = scorer._calculate_graduation_date_penalty(
        later_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert earlier_penalty == pytest.approx(later_penalty)

def test_graduation_date_prefers_desired_date(
    scorer,
    scoring_student
):
    """Verify that graduation on the desired date is preferred."""
    earlier_plan = AcademicPlan(
        "EARLIER",
        scoring_student.student_id
    )

    desired_plan = AcademicPlan(
        "DESIRED",
        scoring_student.student_id
    )

    earlier_plan.add_semester(
        SemesterPlan(2028, "Fall", 0.0, 18.0)
    )

    desired_plan.add_semester(
        SemesterPlan(2029, "Fall", 0.0, 18.0)
    )

    earlier_penalty = scorer._calculate_graduation_date_penalty(
        earlier_plan,
        scoring_student,
        2027,
        "Spring"
    )

    desired_penalty = scorer._calculate_graduation_date_penalty(
        desired_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert desired_penalty < earlier_penalty


@pytest.mark.parametrize(
    "year, semester",
    [
        (2027, "Spring"),
        (2027, "Fall"),
        (2028, "Spring"),
        (2028, "Fall"),
        (2029, "Spring"),
        (2029, "Fall")
    ]
)
def test_graduation_penalties_are_complementary(
    scorer,
    scoring_student,
    scoring_plan,
    year,
    semester
):
    """Verify the relationship between both graduation penalties."""
    scoring_plan.add_semester(
        SemesterPlan(year, semester, 0.0, 18.0)
    )

    early_penalty = scorer._calculate_early_graduation_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    date_penalty = scorer._calculate_graduation_date_penalty(
        scoring_plan,
        scoring_student,
        2027,
        "Spring"
    )

    assert early_penalty + date_penalty == pytest.approx(1.0)

@pytest.fixture
def complete_scoring_plan(
    scoring_student,
    mixed_credit_catalog
):
    """Create a reusable academic plan for scoring tests."""
    plan = AcademicPlan(
        plan_id="COMPLETE-SCORE",
        student_id=scoring_student.student_id
    )

    populate_plan_with_courses(
        plan,
        mixed_credit_catalog,
        ["CS-101", "CS-102"],
        year=2027,
        semester="Spring"
    )

    populate_plan_with_courses(
        plan,
        mixed_credit_catalog,
        ["REL-101"],
        year=2027,
        semester="Fall"
    )

    return plan

# Public scoring interface tests

def test_score_plan_return_type(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify that scoring returns a PlanScore object."""
    result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert isinstance(result, PlanScore)


@pytest.mark.parametrize(
    "attribute, expected",
    [
        ("early_graduation_penalty", 2 / 6),
        ("workload_balance_penalty", 4 / 18),
        ("unnecessary_courses_penalty", 3 / 7),
        ("unnecessary_credits_penalty", 12 / 15.5),
        ("heavy_workload_penalty", 10 / 81),
        ("graduation_date_penalty", 4 / 6)
    ]
)
def test_score_plan_individual_penalties(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan,
    attribute,
    expected
):
    """Verify each penalty returned by the public interface."""
    result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert getattr(result, attribute) == pytest.approx(expected)

def test_score_plan_default_preferences(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify integration with default optimization preferences."""
    result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    preferences = OptimizationPreferences()

    expected = (
        4 * (2 / 6)
        + 4 * (4 / 18)
        + 5 * (3 / 7)
        + 5 * (12 / 15.5)
        + 3 * (10 / 81)
        + 2 * (4 / 6)
    ) / 23

    assert result.calculate_weighted_score(
        preferences
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "weight_attribute, penalty_attribute",
    [
        (
            "early_graduation_weight",
            "early_graduation_penalty"
        ),
        (
            "workload_balance_weight",
            "workload_balance_penalty"
        ),
        (
            "unnecessary_courses_weight",
            "unnecessary_courses_penalty"
        ),
        (
            "unnecessary_credits_weight",
            "unnecessary_credits_penalty"
        ),
        (
            "heavy_workload_weight",
            "heavy_workload_penalty"
        ),
        (
            "graduation_date_weight",
            "graduation_date_penalty"
        )
    ]
)
def test_score_plan_single_objective(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan,
    weight_attribute,
    penalty_attribute
):
    """Verify scoring when only one objective is enabled."""
    weights = {
        "early_graduation_weight": 0,
        "workload_balance_weight": 0,
        "unnecessary_courses_weight": 0,
        "unnecessary_credits_weight": 0,
        "heavy_workload_weight": 0,
        "graduation_date_weight": 0
    }

    weights[weight_attribute] = 5

    preferences = OptimizationPreferences(**weights)

    result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    expected = getattr(result, penalty_attribute)

    assert result.calculate_weighted_score(
        preferences
    ) == pytest.approx(expected)


def test_score_plan_zero_weights(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify scoring when all objectives are disabled."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert result.calculate_weighted_score(
        preferences
    ) == 0.0

def test_score_plan_empty_plan(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    scoring_plan
):
    """Verify all penalties for an empty academic plan."""
    result = scorer.score_plan(
        scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert result == PlanScore(
        early_graduation_penalty=0.0,
        workload_balance_penalty=0.0,
        unnecessary_courses_penalty=0.0,
        unnecessary_credits_penalty=0.0,
        heavy_workload_penalty=0.0,
        graduation_date_penalty=1.0
    )


def test_score_plan_student_mismatch(
    scorer,
    scoring_student,
    mixed_credit_catalog
):
    """Verify that plans belonging to another student are rejected."""
    plan = AcademicPlan(
        "WRONG-STUDENT",
        "OTHER-STUDENT"
    )

    with pytest.raises(
        ValueError,
        match="does not belong to the student"
    ):
        scorer.score_plan(
            plan,
            scoring_student,
            mixed_credit_catalog,
            2027,
            "Spring"
        )


@pytest.mark.parametrize(
    "year, semester",
    [
        (0, "Spring"),
        (-1, "Fall"),
        (2027, "Summer"),
        (2027, ""),
        (2030, "Spring")
    ]
)
def test_score_plan_invalid_start_date(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan,
    year,
    semester
):
    """Verify that invalid planning dates are rejected."""
    with pytest.raises(ValueError):
        scorer.score_plan(
            complete_scoring_plan,
            scoring_student,
            mixed_credit_catalog,
            year,
            semester
        )


def test_score_plan_unknown_course(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    scoring_plan
):
    """Verify that unknown scheduled courses are rejected."""
    semester = SemesterPlan(
        2027,
        "Spring",
        0.0,
        18.0
    )

    unknown_course = Course(
        course_id="UNKNOWN",
        name="Unknown Course",
        credits=4.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Spring", "Fall"]
    )

    semester.add_course(unknown_course)
    scoring_plan.add_semester(semester)

    with pytest.raises(
        ValueError,
        match="unknown courses"
    ):
        scorer.score_plan(
            scoring_plan,
            scoring_student,
            mixed_credit_catalog,
            2027,
            "Spring"
        )

def test_score_plan_deterministic(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify that identical inputs produce identical scores."""
    first_result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    second_result = scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert first_result == second_result


def test_score_plan_does_not_modify_student(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify that scoring does not modify completed courses."""
    original_completed = (
        scoring_student.completed_courses.copy()
    )

    scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert scoring_student.completed_courses == original_completed


def test_score_plan_does_not_modify_plan(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify that scoring does not modify scheduled courses."""
    original_courses = (
        complete_scoring_plan.get_all_course_ids()
    )

    original_semester_count = (
        complete_scoring_plan.get_semester_count()
    )

    original_credits = (
        complete_scoring_plan.get_total_credits()
    )

    scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    assert (
        complete_scoring_plan.get_all_course_ids()
        == original_courses
    )

    assert (
        complete_scoring_plan.get_semester_count()
        == original_semester_count
    )

    assert (
        complete_scoring_plan.get_total_credits()
        == original_credits
    )


def test_score_plan_does_not_modify_catalog(
    scorer,
    scoring_student,
    mixed_credit_catalog,
    complete_scoring_plan
):
    """Verify that scoring does not modify catalog membership."""
    original_courses = {
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
    }

    scorer.score_plan(
        complete_scoring_plan,
        scoring_student,
        mixed_credit_catalog,
        2027,
        "Spring"
    )

    current_courses = {
        course.course_id
        for course in mixed_credit_catalog.get_all_courses()
    }

    assert current_courses == original_courses