"""Defines the Course model used for academic planning."""


class Course:
    """Represents a course within the academic course catalog.

    Stores general course information, prerequisite requirements,
    and semester availability. Section-specific information, such
    as meeting times and instructors, is handled separately.

    Attributes:
        course_id (str): Unique identifier for the course.
        name (str): Full name of the course.
        credits (float): Number of credits awarded upon completion.
        prerequisites (list[str]): IDs of required prerequisite courses.
        requirements (list[str]): Academic requirements the course fulfills.
        offered_semesters (list[str]): Semesters in which the course
            is typically offered.
    """

    def __init__(
        self,
        course_id: str,
        name: str,
        credits: float,
        prerequisites: list[str],
        requirements: list[str],
        offered_semesters: list[str]
    ) -> None:
        """Initialize a course with its academic information."""
        self.course_id = course_id
        self.name = name
        self.credits = credits
        self.prerequisites = prerequisites
        self.requirements = requirements
        self.offered_semesters = offered_semesters

    def is_offered(self, semester: str) -> bool:
        """Determine whether the course is offered in a given semester.

        Args:
            semester: Semester to check, such as "Fall" or "Spring".

        Returns:
            True if the semester is listed in the course's availability;
            otherwise, False.
        """
        return semester in self.offered_semesters

    def has_prerequisites(self) -> bool:
        """Determine whether the course has any prerequisites.

        Returns:
            True if at least one prerequisite exists; otherwise, False.
        """
        return len(self.prerequisites) > 0

    def prerequisites_met(self, completed_courses: set[str]) -> bool:
        """Determine whether a student has completed all prerequisites.

        Args:
            completed_courses: Set of IDs representing courses the
                student has successfully completed.

        Returns:
            True if all prerequisites have been completed or the course
            has no prerequisites; otherwise, False.
        """
        for prerequisite in self.prerequisites:
            # Stop checking as soon as a missing prerequisite is found.
            if prerequisite not in completed_courses:
                return False

        return True

