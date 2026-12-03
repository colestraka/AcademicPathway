"""Defines a single semester within an academic plan."""

from math import isfinite

from models.course import Course


class SemesterPlan:
    """Represents a student's planned courses for one academic semester.

    Attributes:
        year: Calendar year of the semester.
        semester: Academic semester (Fall or Spring).
        min_credits: Minimum desired credit load.
        max_credits: Maximum allowed credit load.
        _courses: Dictionary mapping course IDs to scheduled courses.
    """

    def __init__(
        self,
        year: int,
        semester: str,
        min_credits: float,
        max_credits: float
    ) -> None:
        """Initialize an empty semester plan.

        Args:
            year: Calendar year of the semester.
            semester: Fall or Spring semester.
            min_credits: Minimum desired credit load.
            max_credits: Maximum allowed credit load.

        Raises:
            ValueError: If the year, semester, or credit limits
                are invalid.
        """
        semester = semester.strip().lower()

        if year <= 0:
            raise ValueError("Year must be positive.")

        if semester not in {"fall", "spring"}:
            raise ValueError("Semester must be Fall or Spring.")

        if not isfinite(min_credits) or min_credits < 0:
            raise ValueError(
                "Minimum credits must be finite and nonnegative."
            )

        if not isfinite(max_credits) or max_credits <= 0:
            raise ValueError(
                "Maximum credits must be finite and positive."
            )

        if min_credits > max_credits:
            raise ValueError(
                "Minimum credits cannot exceed maximum credits."
            )

        self.year = year
        self.semester = semester.capitalize()
        self.min_credits = min_credits
        self.max_credits = max_credits
        self._courses: dict[str, Course] = {}

    def contains_course(self, course_id: str) -> bool:
        """Determine whether a course is scheduled.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course is scheduled, otherwise False.
        """
        return course_id in self._courses

    def get_course(self, course_id: str) -> Course | None:
        """Retrieve a scheduled course by its identifier.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            The scheduled Course object, or None if not found.
        """
        return self._courses.get(course_id)

    def get_all_courses(self) -> list[Course]:
        """Retrieve all courses scheduled for the semester.

        Returns:
            A list of scheduled Course objects.
        """
        return list(self._courses.values())

    def get_total_credits(self) -> float:
        """Calculate the total credits of all scheduled courses.

        Returns:
            Total number of scheduled credits.
        """
        return sum(
            (course.credits for course in self._courses.values()),
            0.0
        )

    def get_course_count(self) -> int:
        """Count the courses scheduled for the semester.

        Returns:
            Number of scheduled courses.
        """
        return len(self._courses)

    def get_remaining_capacity(self) -> float:
        """Calculate the remaining credit capacity.

        Returns:
            Number of additional credits that can be scheduled.
        """
        return self.max_credits - self.get_total_credits()

    def can_add_course(self, course: Course) -> bool:
        """Determine whether a course can be scheduled.

        Args:
            course: Course being considered for scheduling.

        Returns:
            True if the course is not already scheduled,
            is offered during the semester, and fits within
            the remaining credit capacity.
        """
        if self.contains_course(course.course_id):
            return False

        if not course.is_offered(self.semester):
            return False

        if course.credits > self.get_remaining_capacity():
            return False

        return True

    def add_course(self, course: Course) -> None:
        """Schedule a course for the semester.

        Args:
            course: Course to schedule.

        Raises:
            TypeError: If the provided object is not a Course.
            ValueError: If the course cannot be scheduled.
        """
        if not isinstance(course, Course):
            raise TypeError("Course must be a Course object.")

        if not self.can_add_course(course):
            raise ValueError(
                f"Course {course.course_id} cannot be added "
                f"to {self.semester} {self.year}."
            )

        self._courses[course.course_id] = course

    def remove_course(self, course_id: str) -> bool:
        """Remove a scheduled course from the semester.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course was removed, otherwise False.
        """
        if not self.contains_course(course_id):
            return False

        del self._courses[course_id]
        return True

    def meets_minimum_credits(self) -> bool:
        """Determine whether the minimum credit load is satisfied.

        Returns:
            True if scheduled credits meet or exceed the
            minimum credit requirement, otherwise False.
        """
        return self.get_total_credits() >= self.min_credits

    def is_valid_credit_load(self) -> bool:
        """Determine whether the semester satisfies both credit limits.

        Returns:
            True if scheduled credits are within the minimum
            and maximum credit limits, otherwise False.
        """
        total_credits = self.get_total_credits()

        return self.min_credits <= total_credits <= self.max_credits