"""Defines the Student model used for personalized academic planning."""
from models.course_catalog import CourseCatalog

class Student:
    """Represents a student and their academic planning preferences.

    Attributes:
        student_id: Unique identifier of the student.
        name: Full name of the student.
        majors: List of declared majors.
        minors: List of declared minors.
        completed_courses: Set of completed course IDs.
        graduation_year: Target graduation year.
        graduation_semester: Target graduation semester.
        min_credits_per_semester: Minimum desired semester credits.
        max_credits_per_semester: Maximum allowed semester credits.
    """

    def __init__(
            self,
            student_id: str,
            name: str,
            majors: list[str],
            minors: list[str],
            completed_courses: set[str],
            graduation_year: int,
            graduation_semester: str,
            min_credits_per_semester: float,
            max_credits_per_semester: float
    ) -> None:
        """Initialize a student with academic information and preferences.

        Raises:
            ValueError: If the student ID, name, graduation date,
                or semester credit limits are invalid.
        """
        # Normalize text inputs before validation.
        student_id = student_id.strip()
        name = name.strip()
        graduation_semester = graduation_semester.strip().lower()

        if not student_id:
            raise ValueError("Student ID cannot be empty.")

        if not name:
            raise ValueError("Student name cannot be empty.")

        if graduation_year <= 0:
            raise ValueError("Graduation year must be positive.")

        if graduation_semester not in {"fall", "spring"}:
            raise ValueError("Graduation semester must be Fall or Spring.")

        if min_credits_per_semester < 0:
            raise ValueError("Minimum credits cannot be negative.")

        if max_credits_per_semester <= 0:
            raise ValueError("Maximum credits must be positive.")

        if min_credits_per_semester > max_credits_per_semester:
            raise ValueError("Minimum credits cannot exceed maximum credits.")

        # Initialize attributes after validation succeeds.
        self.student_id = student_id
        self.name = name
        self.majors = majors.copy()
        self.minors = minors.copy()
        self.completed_courses = completed_courses.copy()
        self.graduation_year = graduation_year
        self.graduation_semester = graduation_semester.capitalize()
        self.min_credits_per_semester = min_credits_per_semester
        self.max_credits_per_semester = max_credits_per_semester

    def complete_course(self, course_id: str) -> None:
        """Record a course as completed by the student.

        Args:
            course_id: Unique identifier of the completed course.

        Raises:
            ValueError: If the course ID is empty.
        """
        course_id = course_id.strip()

        if not course_id:
            raise ValueError("Course ID cannot be empty.")

        self.completed_courses.add(course_id)

    def has_completed_course(self, course_id: str) -> bool:
        """Determine whether the student has completed a course.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course has been completed, otherwise False.
        """
        return course_id.strip() in self.completed_courses

    def remove_completed_course(self, course_id: str) -> bool:
        """Remove a course from the student's completed courses.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course was removed, otherwise False.
        """
        course_id = course_id.strip()

        if course_id not in self.completed_courses:
            return False

        self.completed_courses.remove(course_id)
        return True

    def add_major(self, major: str) -> bool:
        """Add a major to the student's declared majors.

        Args:
            major: Name of the major.

        Returns:
            True if the major was added, otherwise False.

        Raises:
            ValueError: If the major name is empty.
        """
        major = major.strip()

        if not major:
            raise ValueError("Major name cannot be empty.")

        if major in self.majors:
            return False

        self.majors.append(major)
        return True

    def remove_major(self, major: str) -> bool:
        """Remove a major from the student's declared majors.

        Args:
            major: Name of the major.

        Returns:
            True if the major was removed, otherwise False.
        """
        major = major.strip()

        if major not in self.majors:
            return False

        self.majors.remove(major)
        return True

    def add_minor(self, minor: str) -> bool:
        """Add a minor to the student's declared minors.

        Args:
            minor: Name of the minor.

        Returns:
            True if the minor was added, otherwise False.

        Raises:
            ValueError: If the minor name is empty.
        """
        minor = minor.strip()

        if not minor:
            raise ValueError("Minor name cannot be empty.")

        if minor in self.minors:
            return False

        self.minors.append(minor)
        return True

    def remove_minor(self, minor: str) -> bool:
        """Remove a minor from the student's declared minors.

        Args:
            minor: Name of the minor.

        Returns:
            True if the minor was removed, otherwise False.
        """
        minor = minor.strip()

        if minor not in self.minors:
            return False

        self.minors.remove(minor)
        return True

    def get_completed_credits(
            self,
            catalog: CourseCatalog
    ) -> float:
        """Calculate the student's total completed course credits.

        Args:
            catalog: Course catalog containing course credit information.

        Returns:
            The total number of completed credits.

        Raises:
            ValueError: If a completed course does not exist in the catalog.
        """
        total_credits = 0.0

        for course_id in self.completed_courses:
            course = catalog.get_course(course_id)

            # Prevent inaccurate credit totals from missing course records.
            if course is None:
                raise ValueError(
                    f"Completed course {course_id} does not exist in catalog."
                )

            total_credits += course.credits

        return total_credits