"""Tests for automatic academic plan generation."""

import pytest

from algorithms.plan_generator import PlanGenerator
from algorithms.prerequisite_graph import PrerequisiteGraph
from algorithms.plan_validator import PlanValidator
from models.course import Course
from models.course_catalog import CourseCatalog

from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    CreditRequirement,
    ElectiveRequirement
)
from models.semester_plan import SemesterPlan
from models.academic_plan import AcademicPlan

from models.plan_generation_result import PlanGenerationResult
from models.validation_result import ValidationResult, ValidationIssueType

def test_generator_creation(generator, requirement_catalog):
    """Verify that the generator initializes its components."""
    assert generator.catalog is requirement_catalog
    assert isinstance(generator.graph, PrerequisiteGraph)
    assert isinstance(generator.validator, PlanValidator)


def test_generator_invalid_catalog():
    """Verify that an invalid catalog raises a TypeError."""
    with pytest.raises(TypeError):
        PlanGenerator(None)


def test_generator_empty_catalog():
    """Verify that an empty catalog can initialize a generator."""
    catalog = CourseCatalog()

    generator = PlanGenerator(catalog)

    assert generator.catalog is catalog
    assert not generator.graph.has_cycle()


def test_generator_circular_prerequisites():
    """Verify that circular prerequisites are rejected."""
    catalog = CourseCatalog()

    course_a = Course(
        "A", "Course A", 4.0,
        ["B"], [], ["Fall"]
    )

    course_b = Course(
        "B", "Course B", 4.0,
        ["A"], [], ["Spring"]
    )

    catalog.add_course(course_a)
    catalog.add_course(course_b)

    with pytest.raises(ValueError):
        PlanGenerator(catalog)


def test_generator_missing_prerequisite():
    """Verify that missing prerequisite courses are rejected."""
    catalog = CourseCatalog()

    course = Course(
        "A", "Course A", 4.0,
        ["B"], [], ["Fall"]
    )

    catalog.add_course(course)

    with pytest.raises(ValueError):
        PlanGenerator(catalog)

def test_generate_semester_dates_multiple_years(generator):
    """Verify chronological semester generation across years."""
    dates = generator._generate_semester_dates(
        2027, "Fall", 2029, "Fall"
    )

    assert dates == [
        (2027, "Fall"),
        (2028, "Spring"),
        (2028, "Fall"),
        (2029, "Spring"),
        (2029, "Fall")
    ]


def test_generate_semester_dates_same_year(generator):
    """Verify semester generation within one calendar year."""
    dates = generator._generate_semester_dates(
        2027, "Spring", 2027, "Fall"
    )

    assert dates == [
        (2027, "Spring"),
        (2027, "Fall")
    ]


def test_generate_semester_dates_single_semester(generator):
    """Verify that identical start and end dates are allowed."""
    dates = generator._generate_semester_dates(
        2027, "Fall", 2027, "Fall"
    )

    assert dates == [(2027, "Fall")]


def test_generate_semester_dates_year_transition(generator):
    """Verify that Fall advances to Spring of the next year."""
    dates = generator._generate_semester_dates(
        2027, "Fall", 2028, "Spring"
    )

    assert dates == [
        (2027, "Fall"),
        (2028, "Spring")
    ]


def test_generate_semester_dates_normalization(generator):
    """Verify that capitalization and whitespace are normalized."""
    dates = generator._generate_semester_dates(
        2027, " spring ", 2027, "FALL"
    )

    assert dates == [
        (2027, "Spring"),
        (2027, "Fall")
    ]

@pytest.mark.parametrize(
    "start_year, start_semester, end_year, end_semester",
    [
        (0, "Fall", 2028, "Fall"),
        (-1, "Fall", 2028, "Fall"),
        (2027, "Fall", 0, "Fall"),
        (2027, "Fall", -1, "Fall"),
        (2027, "Summer", 2028, "Fall"),
        (2027, "Fall", 2028, "Winter"),
        (2027, "", 2028, "Fall"),
        (2027, "Fall", 2028, ""),
        (2029, "Fall", 2027, "Fall"),
        (2027, "Fall", 2027, "Spring")
    ]
)
def test_generate_semester_dates_invalid_inputs(
    generator,
    start_year,
    start_semester,
    end_year,
    end_semester
):
    """Verify that invalid semester date ranges are rejected."""
    with pytest.raises(ValueError):
        generator._generate_semester_dates(
            start_year,
            start_semester,
            end_year,
            end_semester
        )

def test_get_unsatisfied_requirements(
    generator, planning_student, degree_program
):
    """Verify that incomplete requirements are retrieved."""
    requirements = generator._get_unsatisfied_requirements(
        planning_student, [degree_program]
    )

    assert len(requirements) == 3


def test_get_unsatisfied_requirements_completed(
    generator, planning_student, degree_program
):
    """Verify that satisfied requirements are excluded."""
    planning_student.completed_courses = {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }

    requirements = generator._get_unsatisfied_requirements(
        planning_student, [degree_program]
    )

    assert requirements == []


def test_get_unsatisfied_requirements_no_programs(
    generator, planning_student
):
    """Verify that no programs produce no requirements."""
    requirements = generator._get_unsatisfied_requirements(
        planning_student, []
    )

    assert requirements == []


def test_get_unsatisfied_requirements_multiple_programs(
    generator,
    planning_student,
    degree_program,
    required_requirement
):
    """Verify that requirements from multiple programs are combined."""
    from models.degree_program import DegreeProgram, ProgramType

    second_program = DegreeProgram(
        program_id="SECOND-PROGRAM",
        name="Second Program",
        program_type=ProgramType.MINOR
    )

    second_program.add_requirement(required_requirement)

    requirements = generator._get_unsatisfied_requirements(
        planning_student,
        [degree_program, second_program]
    )

    assert len(requirements) == 4

def test_get_mandatory_courses(
    generator, planning_student, degree_program
):
    """Verify that all incomplete mandatory courses are retrieved."""
    courses = generator._get_mandatory_courses(
        planning_student, [degree_program]
    )

    assert courses == {
        "MCS-101", "MCS-102", "MCS-201"
    }

def test_get_mandatory_courses_partial_completion(
    generator, planning_student, degree_program
):
    """Verify that completed courses are excluded."""
    planning_student.completed_courses = {"MCS-101"}

    courses = generator._get_mandatory_courses(
        planning_student, [degree_program]
    )

    assert courses == {"MCS-102", "MCS-201"}

def test_get_mandatory_courses_all_completed(
    generator, planning_student, degree_program
):
    """Verify that completed mandatory requirements return an empty set."""
    planning_student.completed_courses = {
        "MCS-101", "MCS-102", "MCS-201"
    }

    courses = generator._get_mandatory_courses(
        planning_student, [degree_program]
    )

    assert courses == set()

def test_get_mandatory_courses_multiple_programs(
    generator, planning_student, degree_program
):
    """Verify that overlapping mandatory courses are not duplicated."""
    second_program = DegreeProgram(
        program_id="SECOND-PROGRAM",
        name="Second Program",
        program_type=ProgramType.MINOR
    )

    second_program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="SECOND-CORE",
            name="Second Program Core",
            required_courses={"MCS-201", "MCS-301"}
        )
    )

    courses = generator._get_mandatory_courses(
        planning_student,
        [degree_program, second_program]
    )

    assert courses == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_get_mandatory_courses_optional_requirements(
    generator,
    planning_student,
    empty_program,
    elective_requirement,
    credit_requirement
):
    """Verify that optional requirements do not produce mandatory courses."""
    empty_program.add_requirement(elective_requirement)
    empty_program.add_requirement(credit_requirement)

    courses = generator._get_mandatory_courses(
        planning_student, [empty_program]
    )

    assert courses == set()

def test_get_mandatory_courses_no_programs(
    generator, planning_student
):
    """Verify that no degree programs produce no mandatory courses."""
    courses = generator._get_mandatory_courses(
        planning_student, []
    )

    assert courses == set()

def test_resolve_prerequisites(generator):
    """Verify that direct and indirect prerequisites are included."""
    courses = generator._resolve_prerequisites(
        {"MCS-301"}, set()
    )

    assert courses == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_resolve_prerequisites_completed_courses(generator):
    """Verify that completed prerequisites are excluded."""
    courses = generator._resolve_prerequisites(
        {"MCS-301"}, {"MCS-101", "MCS-102"}
    )

    assert courses == {"MCS-201", "MCS-301"}

def test_resolve_prerequisites_multiple_targets(generator):
    """Verify that prerequisites shared by targets are not duplicated."""
    courses = generator._resolve_prerequisites(
        {"MCS-102", "MCS-301"}, set()
    )

    assert courses == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_resolve_prerequisites_no_dependencies(generator):
    """Verify that a course without prerequisites is preserved."""
    courses = generator._resolve_prerequisites(
        {"MCS-101"}, set()
    )

    assert courses == {"MCS-101"}

def test_resolve_prerequisites_completed_target(generator):
    """Verify that completed targets do not require scheduling."""
    courses = generator._resolve_prerequisites(
        {"MCS-301"}, {"MCS-301"}
    )

    assert courses == set()

def test_resolve_prerequisites_empty_targets(generator):
    """Verify that an empty target set returns an empty set."""
    courses = generator._resolve_prerequisites(
        set(), set()
    )

    assert courses == set()

def test_resolve_prerequisites_unknown_course(generator):
    """Verify that unknown incomplete courses are rejected."""
    with pytest.raises(ValueError):
        generator._resolve_prerequisites(
            {"INVALID-COURSE"}, set()
        )

def test_resolve_prerequisites_preserves_inputs(generator):
    """Verify that prerequisite resolution does not modify inputs."""
    targets = {"MCS-301"}
    completed = {"MCS-101"}

    generator._resolve_prerequisites(targets, completed)

    assert targets == {"MCS-301"}
    assert completed == {"MCS-101"}

def test_get_candidate_courses(
    generator, planning_student, degree_program
):
    """Verify that eligible elective and credit courses are retrieved."""
    courses = generator._get_candidate_courses(
        planning_student, [degree_program]
    )

    assert courses == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_get_candidate_courses_completed(
    generator, planning_student, degree_program
):
    """Verify that completed courses are excluded from candidates."""
    planning_student.completed_courses = {"MCS-101"}

    courses = generator._get_candidate_courses(
        planning_student, [degree_program]
    )

    assert courses == {
        "MCS-102", "MCS-201", "MCS-301"
    }

def test_get_candidate_courses_satisfied_requirement(
    generator, planning_student, degree_program
):
    """Verify that satisfied optional requirements are ignored."""
    planning_student.completed_courses = {
        "MCS-101", "MCS-102"
    }

    courses = generator._get_candidate_courses(
        planning_student, [degree_program]
    )

    assert courses == {"MCS-201", "MCS-301"}

def test_get_candidate_courses_all_satisfied(
    generator, planning_student, degree_program
):
    """Verify that satisfied requirements produce no candidates."""
    planning_student.completed_courses = {
        "MCS-101", "MCS-102", "MCS-201"
    }

    courses = generator._get_candidate_courses(
        planning_student, [degree_program]
    )

    assert courses == set()

def test_get_candidate_courses_mandatory_only(
    generator,
    planning_student,
    empty_program,
    required_requirement
):
    """Verify that mandatory requirements are handled separately."""
    empty_program.add_requirement(required_requirement)

    courses = generator._get_candidate_courses(
        planning_student, [empty_program]
    )

    assert courses == set()

def test_get_candidate_courses_no_programs(
    generator, planning_student
):
    """Verify that no programs produce no candidate courses."""
    courses = generator._get_candidate_courses(
        planning_student, []
    )

    assert courses == set()

def test_elective_contribution_partial(
    generator, elective_requirement
):
    """Verify that partial progress produces a fractional score."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses={"MCS-102"}
    )

    assert contribution == 0.5

def test_elective_contribution_full(
    generator, elective_requirement
):
    """Verify that completing the requirement produces a score of 1."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses={"MCS-102", "MCS-201"}
    )

    assert contribution == 1.0

def test_elective_contribution_completed_courses(
    generator, elective_requirement
):
    """Verify that progress is measured against remaining electives."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses={"MCS-102"},
        new_courses={"MCS-201"}
    )

    assert contribution == 1.0

def test_elective_contribution_already_satisfied(
    generator, elective_requirement
):
    """Verify that satisfied requirements produce no contribution."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses={"MCS-102", "MCS-201"},
        new_courses={"MCS-301"}
    )

    assert contribution == 0.0

def test_elective_contribution_ineligible_courses(
    generator, elective_requirement
):
    """Verify that ineligible courses do not contribute."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses={"MCS-101"}
    )

    assert contribution == 0.0

def test_elective_contribution_excess_courses(
    generator, elective_requirement
):
    """Verify that excess electives do not inflate the score."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses={"MCS-102", "MCS-201", "MCS-301"}
    )

    assert contribution == 1.0

def test_elective_contribution_duplicate_courses(
    generator, elective_requirement
):
    """Verify that completed courses are not counted again."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses={"MCS-102"},
        new_courses={"MCS-102"}
    )

    assert contribution == 0.0

def test_elective_contribution_empty_courses(
    generator, elective_requirement
):
    """Verify that proposing no courses produces no contribution."""
    contribution = generator._calculate_elective_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses=set()
    )

    assert contribution == 0.0

def test_required_contribution_partial(
    generator, required_requirement
):
    """Verify that partial progress produces a fractional score."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses=set(),
        new_courses={"MCS-101"}
    )

    assert contribution == pytest.approx(1 / 3)

def test_required_contribution_full(
    generator, required_requirement
):
    """Verify that completing all required courses produces a score of 1."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses=set(),
        new_courses={"MCS-101", "MCS-102", "MCS-201"}
    )

    assert contribution == 1.0

def test_required_contribution_completed_courses(
    generator, required_requirement
):
    """Verify that progress is measured against missing courses."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses={"MCS-101"},
        new_courses={"MCS-102"}
    )

    assert contribution == 0.5

def test_required_contribution_already_satisfied(
    generator, required_requirement
):
    """Verify that satisfied requirements produce no contribution."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses={"MCS-101", "MCS-102", "MCS-201"},
        new_courses={"MCS-301"}
    )

    assert contribution == 0.0

def test_required_contribution_unrelated_courses(
    generator, required_requirement
):
    """Verify that unrelated courses do not contribute."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses=set(),
        new_courses={"MCS-301"}
    )

    assert contribution == 0.0

def test_required_contribution_duplicate_courses(
    generator, required_requirement
):
    """Verify that previously completed courses are not counted again."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses={"MCS-101"},
        new_courses={"MCS-101", "MCS-102"}
    )

    assert contribution == 0.5

def test_required_contribution_empty_courses(
    generator, required_requirement
):
    """Verify that proposing no courses produces no contribution."""
    contribution = generator._calculate_required_contribution(
        required_requirement,
        completed_courses=set(),
        new_courses=set()
    )

    assert contribution == 0.0

def test_required_contribution_preserves_inputs(
    generator, required_requirement
):
    """Verify that scoring does not modify the original course sets."""
    completed_courses = {"MCS-101"}
    new_courses = {"MCS-102", "MCS-201"}

    generator._calculate_required_contribution(
        required_requirement,
        completed_courses,
        new_courses
    )

    assert completed_courses == {"MCS-101"}
    assert new_courses == {"MCS-102", "MCS-201"}
    assert required_requirement.required_courses == {
        "MCS-101", "MCS-102", "MCS-201"
    }

def test_calculate_total_credits_single_course(generator):
    """Verify that a single course's credits are calculated."""
    credits = generator._calculate_total_credits(
        {"MCS-101"}
    )

    assert credits == 4.0

def test_calculate_total_credits_multiple_courses(generator):
    """Verify that credits from multiple courses are summed."""
    credits = generator._calculate_total_credits(
        {"MCS-101", "MCS-102", "MCS-201"}
    )

    assert credits == 12.0

def test_calculate_total_credits_empty_courses(generator):
    """Verify that an empty course set produces zero credits."""
    credits = generator._calculate_total_credits(set())

    assert credits == 0.0

def test_calculate_total_credits_unknown_course(generator):
    """Verify that unknown courses raise an exception."""
    with pytest.raises(ValueError):
        generator._calculate_total_credits(
            {"MCS-101", "INVALID-COURSE"}
        )

def test_credit_contribution_partial(
    generator, credit_requirement
):
    """Verify that partial credit progress produces a fractional score."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses={"MCS-101"}
    )

    assert contribution == 0.5

def test_credit_contribution_full(
    generator, credit_requirement
):
    """Verify that meeting the credit requirement produces a score of 1."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses={"MCS-101", "MCS-102"}
    )

    assert contribution == 1.0

def test_credit_contribution_completed_courses(
    generator, credit_requirement
):
    """Verify that contribution is based on remaining credits."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses={"MCS-101"},
        new_courses={"MCS-102"}
    )

    assert contribution == 1.0

def test_credit_contribution_already_satisfied(
        generator, credit_requirement
):
    """Verify that satisfied credit requirements produce no contribution."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses={"MCS-101", "MCS-102"},
        new_courses={"MCS-201"}
    )

    assert contribution == 0.0

def test_credit_contribution_excess_credits(
    generator, credit_requirement
):
    """Verify that excess credits do not inflate the contribution."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses={"MCS-101", "MCS-102", "MCS-201"}
    )

    assert contribution == 1.0

def test_credit_contribution_duplicate_courses(
    generator, credit_requirement
):
    """Verify that completed credits are not counted again."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses={"MCS-101"},
        new_courses={"MCS-101"}
    )

    assert contribution == 0.0

def test_credit_contribution_ineligible_courses(
    generator, credit_requirement
):
    """Verify that ineligible courses do not contribute credits."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses={"OTHER-COURSE"}
    )

    assert contribution == 0.0

def test_credit_contribution_empty_courses(
    generator, credit_requirement
):
    """Verify that proposing no courses produces no contribution."""
    contribution = generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses=set()
    )

    assert contribution == 0.0

def test_credit_contribution_preserves_inputs(
    generator, credit_requirement
):
    """Verify that scoring does not modify the original course sets."""
    completed_courses = {"MCS-101"}
    new_courses = {"MCS-102", "MCS-201"}

    generator._calculate_credit_contribution(
        credit_requirement,
        completed_courses,
        new_courses
    )

    assert completed_courses == {"MCS-101"}
    assert new_courses == {"MCS-102", "MCS-201"}

def test_credit_contribution_variable_credits():
    """Verify that contribution uses credit values rather than course counts."""
    catalog = CourseCatalog()

    course_a = Course(
        course_id="A",
        name="Course A",
        credits=4.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Fall"]
    )

    course_b = Course(
        course_id="B",
        name="Course B",
        credits=1.0,
        prerequisites=[],
        requirements=[],
        offered_semesters=["Fall"]
    )

    catalog.add_course(course_a)
    catalog.add_course(course_b)

    generator = PlanGenerator(catalog)

    requirement = CreditRequirement(
        requirement_id="CREDITS",
        name="Credit Requirement",
        eligible_courses={"A", "B"},
        min_credits=5.0
    )

    contribution = generator._calculate_credit_contribution(
        requirement,
        completed_courses=set(),
        new_courses={"B"}
    )

    assert contribution == pytest.approx(0.2)

def test_requirement_contribution_required(
    generator, required_requirement
):
    """Verify that required course requirements are scored correctly."""
    contribution = generator._calculate_requirement_contribution(
        required_requirement,
        completed_courses=set(),
        new_courses={"MCS-101"}
    )

    assert contribution == pytest.approx(1 / 3)

def test_requirement_contribution_elective(
    generator, elective_requirement
):
    """Verify that elective requirements are scored correctly."""
    contribution = generator._calculate_requirement_contribution(
        elective_requirement,
        completed_courses=set(),
        new_courses={"MCS-102"}
    )

    assert contribution == 0.5

def test_requirement_contribution_credit(
    generator, credit_requirement
):
    """Verify that credit requirements are scored correctly."""
    contribution = generator._calculate_requirement_contribution(
        credit_requirement,
        completed_courses=set(),
        new_courses={"MCS-101"}
    )

    assert contribution == 0.5

def test_requirement_contribution_unsupported_type(generator):
    """Verify that unsupported requirement types raise an exception."""
    with pytest.raises(TypeError, match="Unsupported requirement type"):
        generator._calculate_requirement_contribution(
            "INVALID-REQUIREMENT",
            completed_courses=set(),
            new_courses={"MCS-101"}
        )

def test_requirement_contribution_satisfied(
    generator, required_requirement
):
    """Verify that satisfied requirements produce no contribution."""
    contribution = generator._calculate_requirement_contribution(
        required_requirement,
        completed_courses={"MCS-101", "MCS-102", "MCS-201"},
        new_courses={"MCS-301"}
    )

    assert contribution == 0.0

def test_requirement_contribution_multiple_types(
    generator,
    required_requirement,
    elective_requirement,
    credit_requirement
):
    """Verify that different requirement types can be scored together."""
    requirements = [
        required_requirement,
        elective_requirement,
        credit_requirement
    ]

    contributions = [
        generator._calculate_requirement_contribution(
            requirement,
            completed_courses=set(),
            new_courses={"MCS-102"}
        )
        for requirement in requirements
    ]

    assert contributions == pytest.approx([
        1 / 3,
        0.5,
        0.5
    ])

def test_calculate_course_score_no_prerequisites(
    generator, degree_program
):
    """Verify scoring for a course without prerequisites."""
    score = generator._calculate_course_score(
        "MCS-101",
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert score == pytest.approx(5 / 6)

def test_calculate_course_score_with_prerequisites(
    generator, degree_program
):
    """Verify that prerequisite costs and benefits are included."""
    score = generator._calculate_course_score(
        "MCS-102",
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert score == pytest.approx(13 / 12)

def test_calculate_course_score_multiple_dependencies(
    generator, degree_program
):
    """Verify scoring across multiple prerequisite dependencies."""
    score = generator._calculate_course_score(
        "MCS-301",
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert score == pytest.approx(0.75)

def test_calculate_course_score_completed_prerequisite(
    generator, degree_program
):
    """Verify that completed prerequisites introduce no additional cost."""
    score = generator._calculate_course_score(
        "MCS-102",
        completed_courses={"MCS-101"},
        requirements=degree_program.get_all_requirements()
    )

    assert score == pytest.approx(2.0)

def test_calculate_course_score_completed_course(
    generator, degree_program
):
    """Verify that completed candidates provide no additional benefit."""
    score = generator._calculate_course_score(
        "MCS-101",
        completed_courses={"MCS-101"},
        requirements=degree_program.get_all_requirements()
    )

    assert score == 0.0

def test_calculate_course_score_no_requirements(generator):
    """Verify that courses without requirement benefits score zero."""
    score = generator._calculate_course_score(
        "MCS-101",
        completed_courses=set(),
        requirements=[]
    )

    assert score == 0.0

def test_calculate_course_score_unknown_course(
    generator, degree_program
):
    """Verify that unknown candidate courses raise an exception."""
    with pytest.raises(ValueError):
        generator._calculate_course_score(
            "INVALID-COURSE",
            completed_courses=set(),
            requirements=degree_program.get_all_requirements()
        )

def test_calculate_course_score_preserves_inputs(
    generator, degree_program
):
    """Verify that scoring does not modify the original inputs."""
    completed_courses = {"MCS-101"}
    requirements = degree_program.get_all_requirements()
    original_requirements = requirements.copy()

    generator._calculate_course_score(
        "MCS-301",
        completed_courses,
        requirements
    )

    assert completed_courses == {"MCS-101"}
    assert requirements == original_requirements

def test_select_best_course(generator, degree_program):
    """Verify that the highest-scoring candidate is selected."""
    best_course = generator._select_best_course(
        candidate_courses={
            "MCS-101", "MCS-102", "MCS-201", "MCS-301"
        },
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert best_course == "MCS-201"

def test_select_best_course_single_candidate(
    generator, degree_program
):
    """Verify that a single beneficial candidate is selected."""
    best_course = generator._select_best_course(
        candidate_courses={"MCS-101"},
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert best_course == "MCS-101"

def test_select_best_course_empty_candidates(
    generator, degree_program
):
    """Verify that an empty candidate set returns None."""
    best_course = generator._select_best_course(
        candidate_courses=set(),
        completed_courses=set(),
        requirements=degree_program.get_all_requirements()
    )

    assert best_course is None

def test_select_best_course_no_benefit(generator):
    """Verify that candidates with zero benefit are not selected."""
    best_course = generator._select_best_course(
        candidate_courses={"MCS-101", "MCS-201"},
        completed_courses=set(),
        requirements=[]
    )

    assert best_course is None

def test_select_best_course_completed_candidates(
    generator, degree_program
):
    """Verify that completed candidates are not selected."""
    best_course = generator._select_best_course(
        candidate_courses={"MCS-101", "MCS-201"},
        completed_courses={"MCS-101", "MCS-201"},
        requirements=degree_program.get_all_requirements()
    )

    assert best_course is None

def test_select_best_course_tie_breaking(
    generator, required_requirement
):
    """Verify that equal scores are resolved by course ID order."""
    best_course = generator._select_best_course(
        candidate_courses={"MCS-201", "MCS-101"},
        completed_courses=set(),
        requirements=[required_requirement]
    )

    assert best_course == "MCS-101"

def test_select_best_course_dynamic_scoring(
    generator, degree_program
):
    """Verify that completed prerequisites affect candidate selection."""
    best_course = generator._select_best_course(
        candidate_courses={"MCS-102", "MCS-201"},
        completed_courses={"MCS-101", "MCS-201"},
        requirements=degree_program.get_all_requirements()
    )

    assert best_course == "MCS-102"

def test_select_best_course_preserves_inputs(
    generator, degree_program
):
    """Verify that candidate selection preserves the original inputs."""
    candidates = {"MCS-102", "MCS-201", "MCS-301"}
    completed_courses = {"MCS-101"}
    requirements = degree_program.get_all_requirements()
    original_requirements = requirements.copy()

    generator._select_best_course(
        candidates,
        completed_courses,
        requirements
    )

    assert candidates == {
        "MCS-102", "MCS-201", "MCS-301"
    }
    assert completed_courses == {"MCS-101"}
    assert requirements == original_requirements

def test_select_target_courses_complete_program(
    generator, planning_student, degree_program
):
    """Verify that selected courses satisfy a complete degree program."""
    selected = generator._select_target_courses(
        planning_student,
        [degree_program]
    )

    assert selected == {
        "MCS-101", "MCS-102", "MCS-201"
    }

def test_select_target_courses_partial_completion(
    generator, student, degree_program
):
    """Verify that previously completed courses are excluded."""
    selected = generator._select_target_courses(
        student,
        [degree_program]
    )

    assert selected == {"MCS-201"}

def test_select_target_courses_satisfied_program(
    generator, student, degree_program
):
    """Verify that satisfied programs require no additional courses."""
    student.complete_course("MCS-201")

    selected = generator._select_target_courses(
        student,
        [degree_program]
    )

    assert selected == set()

def test_select_target_courses_mandatory_prerequisites(
    generator, planning_student, empty_program
):
    """Verify that mandatory courses include missing prerequisites."""
    requirement = RequiredCourseRequirement(
        requirement_id="ADVANCED",
        name="Advanced Computer Science",
        required_courses={"MCS-301"}
    )

    empty_program.add_requirement(requirement)

    selected = generator._select_target_courses(
        planning_student,
        [empty_program]
    )

    assert selected == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_select_target_courses_greedy_elective(
    generator, planning_student, empty_program
):
    """Verify that greedy selection prefers a lower-cost elective."""
    requirement = ElectiveRequirement(
        requirement_id="ELECTIVE",
        name="Computer Science Elective",
        eligible_courses={"MCS-201", "MCS-301"},
        min_courses=1
    )

    empty_program.add_requirement(requirement)

    selected = generator._select_target_courses(
        planning_student,
        [empty_program]
    )

    assert selected == {"MCS-201"}

def test_select_target_courses_multiple_iterations(
    generator, planning_student, empty_program
):
    """Verify that greedy selection continues until requirements are met."""
    requirement = ElectiveRequirement(
        requirement_id="ELECTIVES",
        name="Computer Science Electives",
        eligible_courses={
            "MCS-101", "MCS-102", "MCS-201"
        },
        min_courses=3
    )

    empty_program.add_requirement(requirement)

    selected = generator._select_target_courses(
        planning_student,
        [empty_program]
    )

    assert selected == {
        "MCS-101", "MCS-102", "MCS-201"
    }

def test_select_target_courses_credit_requirement(
    generator, planning_student, empty_program
):
    """Verify that greedy selection satisfies credit requirements."""
    requirement = CreditRequirement(
        requirement_id="CREDITS",
        name="Computer Science Credits",
        eligible_courses={"MCS-101", "MCS-201"},
        min_credits=8.0
    )

    empty_program.add_requirement(requirement)

    selected = generator._select_target_courses(
        planning_student,
        [empty_program]
    )

    assert selected == {"MCS-101", "MCS-201"}

def test_select_target_courses_multiple_programs(
    generator, planning_student, degree_program
):
    """Verify that multiple programs can be satisfied together."""
    second_program = DegreeProgram(
        program_id="SECOND-PROGRAM",
        name="Second Degree Program",
        program_type=ProgramType.MINOR
    )

    second_program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="SECOND-CORE",
            name="Second Program Core",
            required_courses={"MCS-301"}
        )
    )

    selected = generator._select_target_courses(
        planning_student,
        [degree_program, second_program]
    )

    assert selected == {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

def test_select_target_courses_invalid_program(
    generator, planning_student, empty_program
):
    """Verify that invalid degree programs are rejected."""
    empty_program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="INVALID",
            name="Invalid Requirement",
            required_courses={"UNKNOWN-COURSE"}
        )
    )

    with pytest.raises(ValueError):
        generator._select_target_courses(
            planning_student,
            [empty_program]
        )

def test_select_target_courses_preserves_student(
    generator, student, degree_program
):
    """Verify that projected progress does not modify the student."""
    original_completed = student.completed_courses.copy()

    selected = generator._select_target_courses(
        student,
        [degree_program]
    )

    assert selected == {"MCS-201"}
    assert student.completed_courses == original_completed

def test_dependency_priority_multiple_dependents(generator):
    """Verify that direct and indirect dependents are counted."""
    priority = generator._calculate_dependency_priority(
        "MCS-101",
        remaining_courses={
            "MCS-102", "MCS-201", "MCS-301"
        }
    )

    assert priority == 2

def test_dependency_priority_single_dependent(generator):
    """Verify priority for a course with one relevant dependent."""
    priority = generator._calculate_dependency_priority(
        "MCS-102",
        remaining_courses={"MCS-301"}
    )

    assert priority == 1

def test_dependency_priority_no_dependents(generator):
    """Verify that courses without dependents have zero priority."""
    priority = generator._calculate_dependency_priority(
        "MCS-301",
        remaining_courses={
            "MCS-101", "MCS-102", "MCS-201"
        }
    )

    assert priority == 0

def test_dependency_priority_filters_dependents(generator):
    """Verify that only remaining target courses are counted."""
    priority = generator._calculate_dependency_priority(
        "MCS-101",
        remaining_courses={"MCS-301"}
    )

    assert priority == 1

def test_dependency_priority_empty_remaining(generator):
    """Verify that an empty target set produces zero priority."""
    priority = generator._calculate_dependency_priority(
        "MCS-101",
        remaining_courses=set()
    )

    assert priority == 0

def test_dependency_priority_excludes_self(generator):
    """Verify that a course is not counted as its own dependent."""
    priority = generator._calculate_dependency_priority(
        "MCS-101",
        remaining_courses={
            "MCS-101", "MCS-102", "MCS-301"
        }
    )

    assert priority == 2

def test_dependency_priority_unknown_course(generator):
    """Verify that unknown course IDs raise an exception."""
    with pytest.raises(ValueError):
        generator._calculate_dependency_priority(
            "UNKNOWN-COURSE",
            remaining_courses={"MCS-101"}
        )

def test_dependency_priority_preserves_inputs(generator):
    """Verify that priority calculation preserves the target set."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    original_courses = remaining_courses.copy()

    generator._calculate_dependency_priority(
        "MCS-101",
        remaining_courses
    )

    assert remaining_courses == original_courses

def test_availability_priority_fall_only(generator):
    """Verify priority for a course offered only in Fall."""
    priority = generator._calculate_availability_priority(
        "MCS-301"
    )

    assert priority == 1.0

def test_availability_priority_spring_only(generator):
    """Verify priority for a course offered only in Spring."""
    priority = generator._calculate_availability_priority(
        "MCS-102"
    )

    assert priority == 1.0

def test_availability_priority_both_semesters(generator):
    """Verify priority for a course offered in Fall and Spring."""
    priority = generator._calculate_availability_priority(
        "MCS-101"
    )

    assert priority == 0.5

def test_availability_priority_no_offerings():
    """Verify that unavailable courses receive zero priority."""
    catalog = CourseCatalog()

    course = Course(
        "TEST-101",
        "Unavailable Course",
        4.0,
        [],
        [],
        []
    )

    catalog.add_course(course)
    generator = PlanGenerator(catalog)

    assert generator._calculate_availability_priority(
        "TEST-101"
    ) == 0.0

def test_availability_priority_duplicate_offerings():
    """Verify that duplicate semester offerings are counted once."""
    catalog = CourseCatalog()

    course = Course(
        "TEST-101",
        "Duplicate Offerings",
        4.0,
        [],
        [],
        ["Fall", "Fall"]
    )

    catalog.add_course(course)
    generator = PlanGenerator(catalog)

    assert generator._calculate_availability_priority(
        "TEST-101"
    ) == 1.0

def test_availability_priority_unsupported_semesters():
    """Verify that unsupported semesters do not affect priority."""
    catalog = CourseCatalog()

    course = Course(
        "TEST-101",
        "Summer Course",
        4.0,
        [],
        [],
        ["Summer"]
    )

    catalog.add_course(course)
    generator = PlanGenerator(catalog)

    assert generator._calculate_availability_priority(
        "TEST-101"
    ) == 0.0

def test_availability_priority_mixed_semesters():
    """Verify that only supported semester offerings are counted."""
    catalog = CourseCatalog()

    course = Course(
        "TEST-101",
        "Mixed Offerings",
        4.0,
        [],
        [],
        ["Fall", "Summer"]
    )

    catalog.add_course(course)
    generator = PlanGenerator(catalog)

    assert generator._calculate_availability_priority(
        "TEST-101"
    ) == 1.0

def test_availability_priority_unknown_course(generator):
    """Verify that unknown course IDs raise an exception."""
    with pytest.raises(ValueError):
        generator._calculate_availability_priority(
            "UNKNOWN-COURSE"
        )

def test_scheduling_priority_cs1(generator):
    """Verify combined priority for Computer Science I."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    priority = generator._calculate_scheduling_priority(
        "MCS-101",
        remaining_courses
    )

    assert priority == (2, 0.5, 2)

def test_scheduling_priority_cs2(generator):
    """Verify combined priority for Computer Science II."""
    remaining_courses = {
        "MCS-102", "MCS-201", "MCS-301"
    }

    priority = generator._calculate_scheduling_priority(
        "MCS-102",
        remaining_courses
    )

    assert priority == (1, 1.0, 1)

def test_scheduling_priority_discrete_math(generator):
    """Verify combined priority for Discrete Mathematics."""
    remaining_courses = {
        "MCS-201", "MCS-301"
    }

    priority = generator._calculate_scheduling_priority(
        "MCS-201",
        remaining_courses
    )

    assert priority == (1, 0.5, 1)

def test_scheduling_priority_algorithms(generator):
    """Verify combined priority for a terminal course."""
    priority = generator._calculate_scheduling_priority(
        "MCS-301",
        {"MCS-301"}
    )

    assert priority == (0, 1.0, 0)

def test_scheduling_priority_empty_remaining(generator):
    """Verify priority when no target courses remain."""
    priority = generator._calculate_scheduling_priority(
        "MCS-101",
        set()
    )

    assert priority == (0, 0.5, 0)

def test_scheduling_priority_restricted_courses(generator):
    """Verify that graph priorities reflect remaining courses."""
    priority = generator._calculate_scheduling_priority(
        "MCS-101",
        {"MCS-301"}
    )

    assert priority == (0, 0.5, 1)

def test_scheduling_priority_chain_precedence(generator):
    """Verify that chain length outranks limited availability."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    cs1_priority = generator._calculate_scheduling_priority(
        "MCS-101",
        remaining_courses
    )

    cs2_priority = generator._calculate_scheduling_priority(
        "MCS-102",
        remaining_courses
    )

    assert cs1_priority > cs2_priority

def test_scheduling_priority_availability_precedence(generator):
    """Verify that availability breaks equal chain-length ties."""
    remaining_courses = {
        "MCS-102", "MCS-201", "MCS-301"
    }

    cs2_priority = generator._calculate_scheduling_priority(
        "MCS-102",
        remaining_courses
    )

    discrete_priority = generator._calculate_scheduling_priority(
        "MCS-201",
        remaining_courses
    )

    assert cs2_priority > discrete_priority

def test_scheduling_priority_unknown_course(generator):
    """Verify that unknown course IDs raise an exception."""
    with pytest.raises(ValueError):
        generator._calculate_scheduling_priority(
            "UNKNOWN-COURSE",
            {"MCS-101"}
        )

def test_scheduling_priority_preserves_inputs(generator):
    """Verify that priority calculation preserves remaining courses."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    original_courses = remaining_courses.copy()

    generator._calculate_scheduling_priority(
        "MCS-101",
        remaining_courses
    )

    assert remaining_courses == original_courses

def test_sort_courses_by_priority_all_courses(generator):
    """Verify that courses are sorted by combined priority."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    ordered = generator._sort_courses_by_priority(
        remaining_courses,
        remaining_courses
    )

    assert ordered == [
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    ]

def test_sort_courses_by_priority_subset(generator):
    """Verify that only supplied candidate courses are sorted."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    ordered = generator._sort_courses_by_priority(
        {"MCS-101", "MCS-201"},
        remaining_courses
    )

    assert ordered == ["MCS-101", "MCS-201"]

def test_sort_courses_by_priority_single_course(generator):
    """Verify sorting with a single candidate course."""
    ordered = generator._sort_courses_by_priority(
        {"MCS-101"},
        {"MCS-101", "MCS-102"}
    )

    assert ordered == ["MCS-101"]

def test_sort_courses_by_priority_empty_candidates(generator):
    """Verify that an empty candidate set returns an empty list."""
    ordered = generator._sort_courses_by_priority(
        set(),
        {"MCS-101", "MCS-102"}
    )

    assert ordered == []

def test_sort_courses_by_priority_alphabetical_tie(generator):
    """Verify alphabetical ordering when priorities are equal."""
    ordered = generator._sort_courses_by_priority(
        {"MCS-201", "MCS-101"},
        {"MCS-101", "MCS-201"}
    )

    assert ordered == ["MCS-101", "MCS-201"]

def test_sort_courses_by_priority_availability(generator):
    """Verify that limited availability breaks chain-length ties."""
    ordered = generator._sort_courses_by_priority(
        {"MCS-102", "MCS-201"},
        {"MCS-102", "MCS-201", "MCS-301"}
    )

    assert ordered == ["MCS-102", "MCS-201"]

def test_sort_courses_by_priority_dependency_count():
    """Verify that dependency count breaks remaining priority ties."""
    catalog = CourseCatalog()

    courses = [
        Course("A", "Course A", 4.0, [], [], ["Fall", "Spring"]),
        Course("B", "Course B", 4.0, [], [], ["Fall", "Spring"]),
        Course("C", "Course C", 4.0, ["A"], [], ["Fall"]),
        Course("D", "Course D", 4.0, ["B"], [], ["Fall"]),
        Course("E", "Course E", 4.0, ["B"], [], ["Fall"])
    ]

    for course in courses:
        catalog.add_course(course)

    generator = PlanGenerator(catalog)

    ordered = generator._sort_courses_by_priority(
        {"A", "B"},
        {"A", "B", "C", "D", "E"}
    )

    assert ordered == ["B", "A"]

def test_sort_courses_by_priority_dynamic_changes(generator):
    """Verify that ordering changes with remaining target courses."""
    candidates = {"MCS-101", "MCS-102"}

    first_order = generator._sort_courses_by_priority(
        candidates,
        {"MCS-101", "MCS-102", "MCS-301"}
    )

    second_order = generator._sort_courses_by_priority(
        candidates,
        {"MCS-101", "MCS-301"}
    )

    assert first_order == ["MCS-101", "MCS-102"]
    assert second_order == ["MCS-102", "MCS-101"]

def test_sort_courses_by_priority_unknown_course(generator):
    """Verify that unknown candidate courses are rejected."""
    with pytest.raises(ValueError):
        generator._sort_courses_by_priority(
            {"MCS-101", "UNKNOWN-COURSE"},
            {"MCS-101"}
        )

def test_sort_courses_by_priority_preserves_inputs(generator):
    """Verify that sorting does not modify either input set."""
    candidates = {"MCS-101", "MCS-201"}

    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    original_candidates = candidates.copy()
    original_remaining = remaining_courses.copy()

    generator._sort_courses_by_priority(
        candidates,
        remaining_courses
    )

    assert candidates == original_candidates
    assert remaining_courses == original_remaining

def test_eligible_target_courses_fall(generator):
    """Verify eligible target courses during Fall."""
    remaining_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    eligible = generator._get_eligible_target_courses(
        remaining_courses,
        set(),
        "Fall"
    )

    assert {course.course_id for course in eligible} == {
        "MCS-101", "MCS-201"
    }

def test_eligible_target_courses_spring(generator):
    """Verify Spring eligibility with completed prerequisites."""
    remaining_courses = {
        "MCS-102", "MCS-201", "MCS-301"
    }

    eligible = generator._get_eligible_target_courses(
        remaining_courses,
        {"MCS-101"},
        "Spring"
    )

    assert {course.course_id for course in eligible} == {
        "MCS-102", "MCS-201"
    }

def test_eligible_target_courses_excludes_nontargets(generator):
    """Verify that eligible nontarget courses are excluded."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-101"},
        set(),
        "Fall"
    )

    assert {course.course_id for course in eligible} == {
        "MCS-101"
    }

def test_eligible_target_courses_excludes_completed(generator):
    """Verify that completed courses cannot be scheduled again."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-101", "MCS-201"},
        {"MCS-101"},
        "Fall"
    )

    assert {course.course_id for course in eligible} == {
        "MCS-201"
    }

def test_eligible_target_courses_missing_prerequisites(generator):
    """Verify that courses with missing prerequisites are excluded."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-301"},
        {"MCS-101", "MCS-102"},
        "Fall"
    )

    assert eligible == []

def test_eligible_target_courses_prerequisites_satisfied(generator):
    """Verify eligibility when all prerequisites are completed."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-301"},
        {"MCS-101", "MCS-102", "MCS-201"},
        "Fall"
    )

    assert {course.course_id for course in eligible} == {
        "MCS-301"
    }

def test_eligible_target_courses_unavailable(generator):
    """Verify that unavailable courses are excluded."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-301"},
        {"MCS-101", "MCS-102", "MCS-201"},
        "Spring"
    )

    assert eligible == []

def test_eligible_target_courses_empty_remaining(generator):
    """Verify that no courses are returned without targets."""
    eligible = generator._get_eligible_target_courses(
        set(),
        set(),
        "Fall"
    )

    assert eligible == []

def test_eligible_target_courses_returns_course_objects(generator):
    """Verify that eligible results contain Course objects."""
    eligible = generator._get_eligible_target_courses(
        {"MCS-101", "MCS-201"},
        set(),
        "Fall"
    )

    assert len(eligible) == 2
    assert all(isinstance(course, Course) for course in eligible)

def test_eligible_target_courses_preserves_inputs(generator):
    """Verify that eligibility filtering preserves input sets."""
    remaining_courses = {
        "MCS-102", "MCS-201", "MCS-301"
    }

    completed_courses = {"MCS-101"}

    original_remaining = remaining_courses.copy()
    original_completed = completed_courses.copy()

    generator._get_eligible_target_courses(
        remaining_courses,
        completed_courses,
        "Spring"
    )

    assert remaining_courses == original_remaining
    assert completed_courses == original_completed

def test_schedule_semester_returns_semester_plan(
    generator, planning_student
):
    """Verify that scheduling returns a SemesterPlan object."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101", "MCS-201"},
        set()
    )

    assert isinstance(semester, SemesterPlan)

def test_schedule_semester_information(
    generator, planning_student
):
    """Verify that semester information is initialized correctly."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        set(),
        set()
    )

    assert semester.year == 2027
    assert semester.semester == "Fall"
    assert semester.min_credits == 12.0
    assert semester.max_credits == 18.0

def test_schedule_semester_fall(generator, planning_student):
    """Verify scheduling of eligible Fall target courses."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101", "MCS-102", "MCS-201", "MCS-301"},
        set()
    )

    assert {
        course.course_id
        for course in semester.get_all_courses()
    } == {"MCS-101", "MCS-201"}

    assert semester.get_total_credits() == 8.0

def test_schedule_semester_spring(generator, planning_student):
    """Verify scheduling after prerequisite completion."""
    semester = generator._schedule_semester(
        planning_student,
        2028,
        "Spring",
        {"MCS-102", "MCS-201", "MCS-301"},
        {"MCS-101"}
    )

    assert {
        course.course_id
        for course in semester.get_all_courses()
    } == {"MCS-102", "MCS-201"}

    assert semester.get_total_credits() == 8.0

def test_schedule_semester_maximum_credits(
    generator, planning_student
):
    """Verify that scheduling respects maximum semester credits."""
    planning_student.min_credits_per_semester = 0.0
    planning_student.max_credits_per_semester = 4.0

    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101", "MCS-201"},
        set()
    )

    assert semester.get_total_credits() == 4.0
    assert semester.get_course_count() == 1

def test_schedule_semester_priority(
    generator, planning_student
):
    """Verify that higher-priority courses are scheduled first."""
    planning_student.min_credits_per_semester = 0.0
    planning_student.max_credits_per_semester = 4.0

    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101", "MCS-102", "MCS-201", "MCS-301"},
        set()
    )

    assert semester.contains_course("MCS-101")
    assert not semester.contains_course("MCS-201")

def test_schedule_semester_no_same_semester_prerequisites(
    generator, planning_student
):
    """Verify that newly scheduled courses cannot satisfy prerequisites."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Spring",
        {"MCS-101", "MCS-102"},
        set()
    )

    assert semester.contains_course("MCS-101")
    assert not semester.contains_course("MCS-102")

def test_schedule_semester_excludes_completed(
    generator, planning_student
):
    """Verify that completed courses are not scheduled again."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101", "MCS-201"},
        {"MCS-101"}
    )

    assert not semester.contains_course("MCS-101")
    assert semester.contains_course("MCS-201")

def test_schedule_semester_excludes_nontargets(
    generator, planning_student
):
    """Verify that only remaining target courses are scheduled."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-201"},
        set()
    )

    assert semester.get_course_count() == 1
    assert semester.contains_course("MCS-201")

def test_schedule_semester_empty_targets(
    generator, planning_student
):
    """Verify scheduling when no target courses remain."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        set(),
        set()
    )

    assert semester.get_course_count() == 0
    assert semester.get_total_credits() == 0.0

def test_schedule_semester_no_eligible_courses(
    generator, planning_student
):
    """Verify that a semester can remain empty."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-301"},
        set()
    )

    assert semester.get_course_count() == 0

def test_schedule_semester_underloaded(
    generator, planning_student
):
    """Verify that insufficient minimum credits do not prevent scheduling."""
    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"MCS-101"},
        set()
    )

    assert semester.get_total_credits() == 4.0
    assert not semester.meets_minimum_credits()
    assert not semester.is_valid_credit_load()

def test_schedule_semester_skips_oversized_course(
    planning_student
):
    """Verify that smaller courses are considered after a skipped course."""
    catalog = CourseCatalog()

    courses = [
        Course("A", "Course A", 6.0, [], [], ["Fall"]),
        Course("B", "Course B", 4.0, [], [], ["Fall"]),
        Course("C", "Course C", 2.0, [], [], ["Fall"])
    ]

    for course in courses:
        catalog.add_course(course)

    generator = PlanGenerator(catalog)

    planning_student.min_credits_per_semester = 0.0
    planning_student.max_credits_per_semester = 8.0

    semester = generator._schedule_semester(
        planning_student,
        2027,
        "Fall",
        {"A", "B", "C"},
        set()
    )

    assert semester.contains_course("A")
    assert not semester.contains_course("B")
    assert semester.contains_course("C")
    assert semester.get_total_credits() == 8.0

def test_schedule_semester_preserves_inputs(
    generator, planning_student
):
    """Verify that scheduling does not modify existing planning state."""
    remaining_courses = {
        "MCS-102", "MCS-201", "MCS-301"
    }

    completed_courses = {"MCS-101"}

    original_remaining = remaining_courses.copy()
    original_completed = completed_courses.copy()
    original_student = planning_student.completed_courses.copy()

    generator._schedule_semester(
        planning_student,
        2028,
        "Spring",
        remaining_courses,
        completed_courses
    )

    assert remaining_courses == original_remaining
    assert completed_courses == original_completed
    assert planning_student.completed_courses == original_student

def test_schedule_semester_invalid_semester(
    generator, planning_student
):
    """Verify that invalid semester names are rejected."""
    with pytest.raises(ValueError):
        generator._schedule_semester(
            planning_student,
            2027,
            "Winter",
            {"MCS-101"},
            set()
        )

def test_generate_plan_returns_generation_result(
    generator, planning_student, full_cs_program
):
    """Verify that generation returns a PlanGenerationResult."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert isinstance(result, PlanGenerationResult)
    assert isinstance(plan, AcademicPlan)
    assert isinstance(result.validation_result, ValidationResult)

def test_generate_plan_information(
    generator, planning_student, full_cs_program
):
    """Verify that generated plans contain correct identifiers."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.plan_id == "PLAN-001"
    assert plan.student_id == planning_student.student_id

def test_generate_plan_all_target_courses(
    generator, planning_student, full_cs_program
):
    """Verify that all target courses are scheduled when possible."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_all_course_ids() == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }

def test_generate_plan_semester_count(
    generator, planning_student, full_cs_program
):
    """Verify the number of semesters needed to schedule all targets."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_semester_count() == 3

def test_generate_plan_total_credits(
    generator, planning_student, full_cs_program
):
    """Verify total credits across all generated semesters."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_total_credits() == 16.0

def test_generate_plan_chronological_scheduling(
    generator, planning_student, full_cs_program
):
    """Verify that courses are assigned to appropriate semesters."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    fall_2027 = plan.get_semester(2027, "Fall")
    spring_2028 = plan.get_semester(2028, "Spring")
    fall_2028 = plan.get_semester(2028, "Fall")

    assert fall_2027 is not None
    assert spring_2028 is not None
    assert fall_2028 is not None

    assert fall_2027.contains_course("MCS-101")
    assert fall_2027.contains_course("MCS-201")
    assert spring_2028.contains_course("MCS-102")
    assert fall_2028.contains_course("MCS-301")

def test_generate_plan_maximum_credits(
    generator, planning_student, full_cs_program
):
    """Verify that every semester respects maximum credit limits."""
    planning_student.min_credits_per_semester = 0.0
    planning_student.max_credits_per_semester = 4.0

    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    for semester in plan.get_all_semesters():
        assert semester.get_total_credits() <= 4.0

def test_generate_plan_respects_prerequisites(
    generator, planning_student, full_cs_program
):
    """Verify that prerequisites are completed before dependent courses."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    completed_courses = planning_student.completed_courses.copy()

    for semester in plan.get_all_semesters():
        courses = semester.get_all_courses()

        for course in courses:
            assert course.prerequisites_met(completed_courses)

        completed_courses.update(
            course.course_id for course in courses
        )

def test_generate_plan_respects_availability(
    generator, planning_student, full_cs_program
):
    """Verify that courses are scheduled only when offered."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    for semester in plan.get_all_semesters():
        for course in semester.get_all_courses():
            assert course.is_offered(semester.semester)

def test_generate_plan_no_duplicate_courses(
    generator, planning_student, full_cs_program
):
    """Verify that courses are not scheduled more than once."""
    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    seen_courses: set[str] = set()

    for semester in plan.get_all_semesters():
        for course in semester.get_all_courses():
            assert course.course_id not in seen_courses

            seen_courses.add(course.course_id)

def test_generate_plan_excludes_completed(
    generator, planning_student, full_cs_program
):
    """Verify that previously completed courses are not rescheduled."""
    planning_student.completed_courses = {
        "MCS-101",
        "MCS-201"
    }

    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_all_course_ids() == {
        "MCS-102",
        "MCS-301"
    }

def test_generate_plan_preserves_empty_semesters(
    generator, planning_student, full_cs_program
):
    """Verify that planning continues through unavailable semesters."""
    planning_student.completed_courses = {
        "MCS-101",
        "MCS-201"
    }

    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    fall_2027 = plan.get_semester(2027, "Fall")
    spring_2028 = plan.get_semester(2028, "Spring")

    assert fall_2027 is not None
    assert spring_2028 is not None

    assert fall_2027.get_course_count() == 0
    assert spring_2028.contains_course("MCS-102")

def test_generate_plan_early_termination(
    generator, planning_student, full_cs_program
):
    """Verify that generation stops once all targets are scheduled."""
    planning_student.graduation_year = 2030

    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_semester_count() == 3

    last_semester = plan.get_last_semester()

    assert last_semester is not None
    assert last_semester.year == 2028
    assert last_semester.semester == "Fall"

def test_generate_plan_incomplete_by_deadline(
    generator, planning_student, full_cs_program
):
    """Verify that incomplete plans respect the graduation deadline."""
    planning_student.graduation_year = 2027
    planning_student.graduation_semester = "Fall"

    result = generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )
    plan = result.plan

    assert plan.get_semester_count() == 1

    assert plan.get_all_course_ids() == {
        "MCS-101",
        "MCS-201"
    }

    assert not plan.contains_course("MCS-102")
    assert not plan.contains_course("MCS-301")

def test_generate_plan_preserves_student(
    generator, planning_student, full_cs_program
):
    """Verify that projected completion does not modify student data."""
    planning_student.completed_courses = {"MCS-101"}

    original_completed = planning_student.completed_courses.copy()

    generator.generate_plan(
        "PLAN-001",
        planning_student,
        [full_cs_program],
        2027,
        "Fall"
    )

    assert planning_student.completed_courses == original_completed


def test_generate_plan_successful(
    generator, planning_student, full_cs_program
):
    """Verify successful generation of a complete and valid plan."""
    planning_student.min_credits_per_semester = 0.0
    planning_student.max_credits_per_semester = 8.0

    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    assert result.is_complete
    assert result.is_successful
    assert result.validation_result.is_valid
    assert result.unscheduled_courses == set()


def test_generate_plan_complete_but_invalid(
    generator, planning_student, full_cs_program
):
    """Verify that complete plans may still violate constraints."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    assert result.is_complete
    assert not result.is_successful
    assert not result.validation_result.is_valid
    assert result.unscheduled_courses == set()


def test_generate_plan_reports_invalid_credit_load(
    generator, planning_student, full_cs_program
):
    """Verify that underloaded semesters produce validation issues."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    issues = result.validation_result.get_issues_by_type(
        ValidationIssueType.INVALID_CREDIT_LOAD
    )

    assert len(issues) == 3


def test_generate_plan_reports_unscheduled_courses(
    generator, planning_student, full_cs_program
):
    """Verify that remaining targets are reported after the deadline."""
    planning_student.graduation_year = 2027
    planning_student.graduation_semester = "Fall"

    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    assert result.unscheduled_courses == {"MCS-102", "MCS-301"}
    assert not result.is_complete
    assert not result.is_successful


def test_generate_plan_reports_unsatisfied_requirements(
    generator, planning_student, full_cs_program
):
    """Verify that incomplete degree requirements are reported."""
    planning_student.graduation_year = 2027
    planning_student.graduation_semester = "Fall"
    planning_student.min_credits_per_semester = 0.0

    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    issues = result.validation_result.get_issues_by_type(
        ValidationIssueType.UNSATISFIED_REQUIREMENT
    )

    assert len(issues) == 1
    assert not result.validation_result.is_valid


def test_generate_plan_already_satisfied(
    generator, planning_student, full_cs_program
):
    """Verify generation when all degree requirements are satisfied."""
    planning_student.completed_courses = {
        "MCS-101", "MCS-102", "MCS-201", "MCS-301"
    }

    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    assert result.plan.get_semester_count() == 0
    assert result.is_complete
    assert result.is_successful
    assert result.validation_result.is_valid


def test_generate_plan_no_prerequisite_issues(
    generator, planning_student, full_cs_program
):
    """Verify that generated plans contain no prerequisite violations."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    issues = result.validation_result.get_issues_by_type(
        ValidationIssueType.MISSING_PREREQUISITE
    )

    assert issues == []


def test_generate_plan_no_availability_issues(
    generator, planning_student, full_cs_program
):
    """Verify that generated courses are offered when scheduled."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    issues = result.validation_result.get_issues_by_type(
        ValidationIssueType.COURSE_UNAVAILABLE
    )

    assert issues == []


def test_generate_plan_no_duplicate_issues(
    generator, planning_student, full_cs_program
):
    """Verify that generated plans contain no duplicate courses."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    issues = result.validation_result.get_issues_by_type(
        ValidationIssueType.DUPLICATE_COURSE
    )

    assert issues == []


def test_generate_plan_validation_consistency(
    generator, planning_student, full_cs_program
):
    """Verify that integrated and independent validation agree."""
    result = generator.generate_plan(
        "PLAN-001", planning_student, [full_cs_program], 2027, "Fall"
    )

    independent_validation = generator.validator.validate(
        result.plan, planning_student, [full_cs_program]
    )

    assert result.validation_result.is_valid == independent_validation.is_valid
    assert (
        result.validation_result.get_all_issues()
        == independent_validation.get_all_issues()
    )
