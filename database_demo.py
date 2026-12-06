"""Demonstrate database-backed academic planning."""

from uuid import uuid4

from database.connection import DatabaseManager
from services.academic_planning_service import (
    AcademicPlanningService
)

from main import (
    create_catalog,
    create_degree_program,
    create_student,
    display_result
)


def seed_database(service: AcademicPlanningService) -> None:
    """Populate the demonstration database with sample data.

    Args:
        service: Academic planning service responsible for storage.

    Raises:
        ValueError: If the demonstration catalog is partially populated.
    """
    catalog = create_catalog()
    program = create_degree_program()
    student = create_student()

    courses = catalog.get_all_courses()

    missing_courses = [
        course
        for course in courses
        if service.course_repository.get_course(
            course.course_id
        ) is None
    ]

    # Avoid inserting duplicate courses or partially seeding a catalog.
    if len(missing_courses) == len(courses):
        service.course_repository.add_courses(courses)

    elif missing_courses:
        raise ValueError(
            "The demonstration catalog is partially populated."
        )

    if service.program_repository.get_program(
        program.program_id
    ) is None:
        service.program_repository.add_program(program)

    if service.student_repository.get_student(
        student.student_id
    ) is None:
        service.student_repository.add_student(student)


def main() -> None:
    """Demonstrate persistent academic plan generation."""
    database = DatabaseManager("academic_pathway_demo.db")
    database.initialize_database()

    service = AcademicPlanningService(database)

    seed_database(service)

    student = create_student()
    program = create_degree_program()

    # Generate a unique identifier so repeated runs do not conflict.
    plan_id = f"DEMO-{uuid4().hex[:12]}"

    result = service.generate_plan(
        plan_id=plan_id,
        student_id=student.student_id,
        program_ids=[program.program_id],
        start_year=2027,
        start_semester="Spring",
        save=True
    )

    display_result(result)

    if not result.is_successful:
        print("\nPlan generation was unsuccessful.")
        return

    # Recreate the service to demonstrate independent retrieval.
    restored_service = AcademicPlanningService(
        DatabaseManager("academic_pathway_demo.db")
    )

    restored_plan = restored_service.plan_repository.get_plan(
        plan_id
    )

    if restored_plan is None:
        raise RuntimeError("Saved plan could not be retrieved.")

    validation = restored_service.validate_plan(
        plan_id=plan_id,
        program_ids=[program.program_id]
    )

    print("\nDATABASE VERIFICATION")
    print("-" * 50)
    print(f"Retrieved plan: {restored_plan.plan_id}")
    print(f"Student: {restored_plan.student_id}")
    print(f"Semesters: {restored_plan.get_semester_count()}")
    print(f"Credits: {restored_plan.get_total_credits()}")
    print(f"Valid: {validation.is_valid}")

    saved_plans = restored_service.plan_repository.get_plans_by_student(
        student.student_id
    )

    print(f"Total saved plans: {len(saved_plans)}")


if __name__ == "__main__":
    main()