"""Populate the application database with demonstration data."""

from api.dependencies import get_planning_service
from database_demo import seed_database


def main() -> None:
    """Initialize and populate the application database."""
    service = get_planning_service()

    seed_database(service)

    print("Database seeded successfully.")
    print(
        f"Courses: "
        f"{len(service.course_repository.get_all_courses())}"
    )
    print(
        f"Students: "
        f"{len(service.student_repository.get_all_students())}"
    )
    print(
        f"Programs: "
        f"{len(service.program_repository.get_all_programs())}"
    )


if __name__ == "__main__":
    main()