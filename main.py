"""Demonstrate the Academic Pathway Optimizer."""

from algorithms.plan_generator import PlanGenerator
from models.course import Course
from models.course_catalog import CourseCatalog
from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)
from models.student import Student
from models.plan_generation_result import PlanGenerationResult

from time import perf_counter

from algorithms.plan_optimizer import PlanOptimizer
from algorithms.plan_scorer import PlanScorer
from models.optimization_preferences import OptimizationPreferences
from models.optimization_result import OptimizationResult


def create_catalog() -> CourseCatalog:
    """Create a fictional computer science course catalog.

    Returns:
        A populated course catalog.
    """
    catalog = CourseCatalog()

    courses = [
        Course(
            "MCS-101", "Computer Science I", 4.0,
            [], ["Computer Science"], ["Fall", "Spring"]
        ),
        Course(
            "MCS-102", "Computer Science II", 4.0,
            ["MCS-101"], ["Computer Science"], ["Spring"]
        ),
        Course(
            "MCS-201", "Discrete Mathematics", 4.0,
            [], ["Computer Science"], ["Fall", "Spring"]
        ),
        Course(
            "MCS-210", "Introduction to Data", 4.0,
            ["MCS-101"], ["Computer Science"], ["Fall", "Spring"]
        ),
        Course(
            "MCS-301", "Algorithms", 4.0,
            ["MCS-102", "MCS-201"],
            ["Computer Science"], ["Fall"]
        ),
        Course(
            "MCS-302", "Database Systems", 4.0,
            ["MCS-210"], ["Computer Science"], ["Spring"]
        ),
        Course(
            "MCS-303", "Software Engineering", 4.0,
            ["MCS-102"], ["Computer Science"], ["Fall"]
        ),
        Course(
            "MCS-304", "Artificial Intelligence", 4.0,
            ["MCS-301"], ["Computer Science"], ["Spring"]
        ),
        Course(
            "MCS-401", "Senior Capstone", 4.0,
            ["MCS-301", "MCS-303"],
            ["Computer Science"], ["Spring"]
        )
    ]

    for course in courses:
        catalog.add_course(course)

    return catalog


def create_degree_program() -> DegreeProgram:
    """Create a fictional computer science degree program.

    Returns:
        A computer science program with core, elective,
        and credit requirements.
    """
    program = DegreeProgram(
        program_id="CS-MAJOR",
        name="Computer Science",
        program_type=ProgramType.MAJOR,
        description="Fictional computer science degree program."
    )

    program.add_requirement(
        RequiredCourseRequirement(
            requirement_id="CS-CORE",
            name="Computer Science Core",
            required_courses={
                "MCS-101",
                "MCS-102",
                "MCS-201",
                "MCS-210",
                "MCS-301",
                "MCS-303",
                "MCS-401"
            }
        )
    )

    program.add_requirement(
        ElectiveRequirement(
            requirement_id="CS-ELECTIVES",
            name="Computer Science Electives",
            eligible_courses={
                "MCS-302",
                "MCS-304"
            },
            min_courses=1
        )
    )

    program.add_requirement(
        CreditRequirement(
            requirement_id="CS-CREDITS",
            name="Computer Science Credits",
            eligible_courses={
                "MCS-101",
                "MCS-102",
                "MCS-201",
                "MCS-210",
                "MCS-301",
                "MCS-302",
                "MCS-303",
                "MCS-304",
                "MCS-401"
            },
            min_credits=32.0
        )
    )

    return program


def create_student() -> Student:
    """Create a sample student for academic planning.

    Returns:
        A student with previously completed coursework.
    """
    return Student(
        student_id="S001",
        name="Sample Student",
        majors=["Computer Science"],
        minors=[],
        completed_courses={"MCS-101"},
        graduation_year=2029,
        graduation_semester="Spring",
        min_credits_per_semester=4.0,
        max_credits_per_semester=16.0
    )


def display_result(result: PlanGenerationResult) -> None:
    """Display a generated academic plan and its validation results.

    Args:
        result: Outcome of academic plan generation.
    """
    plan = result.plan

    print("\n" + "=" * 60)
    print("GENERATED ACADEMIC PLAN")
    print("=" * 60)

    print(f"Plan ID: {plan.plan_id}")
    print(f"Student ID: {plan.student_id}")

    for semester in plan.get_all_semesters():
        print(f"\n{semester.semester} {semester.year}")
        print("-" * 60)

        for course in semester.get_all_courses():
            print(
                f"{course.course_id:<10}"
                f"{course.name:<35}"
                f"{course.credits:>5.1f}"
            )

        print(
            f"Semester credits: "
            f"{semester.get_total_credits():.1f}"
        )

    print("\n" + "=" * 60)
    print("PLAN SUMMARY")
    print("=" * 60)

    print(f"Total semesters: {plan.get_semester_count()}")
    print(f"Total courses: {len(plan.get_all_course_ids())}")
    print(f"Total planned credits: {plan.get_total_credits():.1f}")
    print(f"Complete: {result.is_complete}")
    print(f"Valid: {result.validation_result.is_valid}")
    print(f"Successful: {result.is_successful}")

    print("\nUNSCHEDULED COURSES")
    print("-" * 60)

    if result.unscheduled_courses:
        for course_id in sorted(result.unscheduled_courses):
            print(course_id)
    else:
        print("None")

    print("\nVALIDATION RESULTS")
    print("-" * 60)

    if result.validation_result.is_valid:
        print("No validation issues found.")
    else:
        for issue in result.validation_result.get_all_issues():
            print(f"[{issue.issue_type.value}] {issue.message}")

    print("=" * 60)

def display_optimization_result(
    result: OptimizationResult,
    preferences: OptimizationPreferences
) -> None:
    """Display academic plan optimization results.

    Args:
        result: Result produced by the academic plan optimizer.
        preferences: Optimization weights used during search.
    """
    print("\n" + "=" * 60)
    print("OPTIMIZED ACADEMIC PLAN")
    print("=" * 60)

    print(f"Successful: {result.is_successful}")
    print(f"Optimal: {result.is_optimal}")
    print(f"Search completed: {result.search_completed}")
    print(f"States explored: {result.states_explored:,}")
    print(f"Valid plans found: {result.valid_plans_found:,}")

    print(f"Cache hits: {result.cache_hits}")
    print(f"Cache misses: {result.cache_misses}")
    print(f"Cache hit rate: {result.cache_hit_rate:.2f}%")

    if not result.is_successful:
        print("\nNo valid academic plan was discovered.")
        return

    plan = result.plan
    score = result.score

    if plan is None or score is None:
        return

    for semester in plan.get_all_semesters():
        print(f"\n{semester.semester} {semester.year}")
        print("-" * 40)

        for course in semester.get_all_courses():
            print(
                f"{course.course_id}: {course.name} "
                f"({course.credits:g} credits)"
            )

        print(
            f"Semester credits: "
            f"{semester.get_total_credits():g}"
        )

    print("\nPLAN SUMMARY")
    print("-" * 40)

    print(f"Total semesters: {plan.get_semester_count()}")
    print(f"Total courses: {len(plan.get_all_course_ids())}")
    print(f"Total credits: {plan.get_total_credits():g}")

    print("\nOPTIMIZATION PENALTIES")
    print("-" * 40)

    print(
        f"Early graduation: "
        f"{score.early_graduation_penalty:.4f}"
    )

    print(
        f"Workload balance: "
        f"{score.workload_balance_penalty:.4f}"
    )

    print(
        f"Unnecessary courses: "
        f"{score.unnecessary_courses_penalty:.4f}"
    )

    print(
        f"Unnecessary credits: "
        f"{score.unnecessary_credits_penalty:.4f}"
    )

    print(
        f"Heavy workload: "
        f"{score.heavy_workload_penalty:.4f}"
    )

    print(
        f"Graduation date: "
        f"{score.graduation_date_penalty:.4f}"
    )

    print(
        f"\nWeighted optimization score: "
        f"{score.calculate_weighted_score(preferences):.6f}"
    )

def compare_plans(
    greedy_result: PlanGenerationResult,
    optimized_result: OptimizationResult,
    student: Student,
    catalog: CourseCatalog,
    preferences: OptimizationPreferences,
    start_year: int,
    start_semester: str
) -> None:
    """Compare greedy and optimized academic plans.

    Args:
        greedy_result: Result produced by the greedy generator.
        optimized_result: Result produced by the optimizer.
        student: Student associated with both plans.
        catalog: Course catalog used for scoring.
        preferences: Shared optimization objective weights.
        start_year: First year of the planning period.
        start_semester: First semester of the planning period.
    """
    print("\n" + "=" * 60)
    print("ALGORITHM COMPARISON")
    print("=" * 60)

    if not greedy_result.is_successful:
        print("The greedy generator did not produce a valid plan.")
        return

    if not optimized_result.is_successful:
        print("The optimizer did not discover a valid plan.")
        return

    if optimized_result.plan is None or optimized_result.score is None:
        return

    scorer = PlanScorer()

    greedy_plan = greedy_result.plan
    optimized_plan = optimized_result.plan

    greedy_score = scorer.score_plan(
        greedy_plan,
        student,
        catalog,
        start_year,
        start_semester
    ).calculate_weighted_score(preferences)

    optimized_score = (
        optimized_result.score.calculate_weighted_score(
            preferences
        )
    )

    print(f"{'Metric':<25}{'Greedy':>15}{'Optimized':>15}")
    print("-" * 55)

    print(
        f"{'Semesters':<25}"
        f"{greedy_plan.get_semester_count():>15}"
        f"{optimized_plan.get_semester_count():>15}"
    )

    print(
        f"{'Courses':<25}"
        f"{len(greedy_plan.get_all_course_ids()):>15}"
        f"{len(optimized_plan.get_all_course_ids()):>15}"
    )

    print(
        f"{'Credits':<25}"
        f"{greedy_plan.get_total_credits():>15.2f}"
        f"{optimized_plan.get_total_credits():>15.2f}"
    )

    print(
        f"{'Weighted score':<25}"
        f"{greedy_score:>15.6f}"
        f"{optimized_score:>15.6f}"
    )

    if greedy_score > 0:
        improvement = (
            (greedy_score - optimized_score)
            / greedy_score
        ) * 100

        print(f"\nScore improvement: {improvement:.2f}%")

    if optimized_score < greedy_score:
        print("The optimized plan has a better score.")
    elif optimized_score > greedy_score:
        print("The greedy plan has a better score.")
    else:
        print("Both plans have identical scores.")


def main() -> None:
    """Demonstrate academic plan generation and optimization."""
    catalog = create_catalog()
    degree_program = create_degree_program()
    student = create_student()

    programs = [degree_program]

    start_year = 2027
    start_semester = "Spring"

    preferences = OptimizationPreferences()

    # Run the greedy academic plan generator.
    generator = PlanGenerator(catalog)

    greedy_start = perf_counter()

    greedy_result = generator.generate_plan(
        plan_id="GREEDY-001",
        student=student,
        programs=programs,
        start_year=start_year,
        start_semester=start_semester
    )

    greedy_elapsed = perf_counter() - greedy_start

    display_result(greedy_result)

    print(f"\nGeneration time: {greedy_elapsed:.6f} seconds")

    # Run the recursive academic plan optimizer.
    optimizer = PlanOptimizer(catalog)

    optimization_start = perf_counter()

    optimized_result = optimizer.optimize_plan(
        plan_id="OPT-001",
        student=student,
        programs=programs,
        start_year=start_year,
        start_semester=start_semester,
        preferences=preferences,
        max_states=100_000
    )

    optimization_elapsed = (
        perf_counter() - optimization_start
    )

    display_optimization_result(
        optimized_result,
        preferences
    )

    print(
        f"\nOptimization time: "
        f"{optimization_elapsed:.6f} seconds"
    )

    # Compare both algorithms using identical preferences.
    compare_plans(
        greedy_result,
        optimized_result,
        student,
        catalog,
        preferences,
        start_year,
        start_semester
    )

    print("\nPERFORMANCE COMPARISON")
    print("-" * 40)

    print(f"Greedy time: {greedy_elapsed:.6f} seconds")
    print(f"Optimizer time: {optimization_elapsed:.6f} seconds")

    if greedy_elapsed > 0:
        runtime_ratio = optimization_elapsed / greedy_elapsed

        print(f"Runtime ratio: {runtime_ratio:.2f}x")


if __name__ == "__main__":
    main()