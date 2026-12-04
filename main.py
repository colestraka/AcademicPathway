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


def main() -> None:
    """Run the academic pathway optimization demonstration."""
    catalog = create_catalog()
    program = create_degree_program()
    student = create_student()

    generator = PlanGenerator(catalog)

    result = generator.generate_plan(
        plan_id="PLAN-001",
        student=student,
        programs=[program],
        start_year=2027,
        start_semester="Spring"
    )

    display_result(result)


if __name__ == "__main__":
    main()