"""Defines the course catalog used to manage academic courses."""
from models.course import Course


class CourseCatalog:
    """Manages a collection of courses using unique course IDs.

    Provides centralized access to courses and supports efficient
    retrieval, insertion, removal, and filtering.

    Attributes:
        _courses (dict[str, Course]): Dictionary mapping unique
            course IDs to Course objects.
    """

    def __init__(self) -> None:
        """Initialize an empty course catalog."""
        self._courses: dict[str, Course] = {}

    def add_course(self, course: Course) -> None:
        """Add a course to the catalog.
        Args:
            course: Course object to add.

        Raises:
            ValueError: If the course ID already exists in the catalog.
        """
        key = course.course_id

        if key in self._courses:
            raise ValueError(f"Course {key} already exists in catalog")

        self._courses[key] = course

    def contains_course(self, course_id: str) -> bool:
        """Determine whether a course exists in the catalog.
        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course exists, otherwise False.
        """
        return course_id in self._courses

    def get_course(self, course_id: str) -> Course | None:
        """Retrieve a course by its unique identifier.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            The matching Course object, or None if the course
            does not exist in the catalog.
        """
        return self._courses.get(course_id)

    def get_all_courses(self) -> list[Course]:
        """Retrieve all courses in the catalog.

        Returns:
            A list containing all Course objects in the catalog.
        """
        return list(self._courses.values())

    def remove_course(self, course_id: str) -> bool:
        """Remove a course from the catalog.

        Args:
            course_id: Unique identifier of the course to remove.

        Returns:
            True if the course was removed, otherwise False.
        """
        if course_id not in self._courses:
            return False

        del self._courses[course_id]
        return True

    def get_courses_by_semester(self, semester: str) -> list[Course]:
        """Retrieve courses offered during a specified semester.

        Args:
            semester: Semester to filter by.

        Returns:
            A list of courses offered during the specified semester.
        """
        return [
            course for course in self._courses.values()
            if course.is_offered(semester)
        ]

    def get_courses_by_requirement(self, requirement: str) -> list[Course]:
        """Retrieve courses satisfying a specified academic requirement.

        Args:
            requirement: Academic requirement to filter by.

        Returns:
            A list of courses satisfying the specified requirement.
        """
        return [
            course for course in self._courses.values()
            if requirement in course.requirements
        ]

    def get_eligible_courses(
            self, completed_courses: set[str], semester: str
    ) -> list[Course]:
        """Retrieve courses a student is eligible to take.

        A course is eligible if it is offered during the specified
        semester, all prerequisites have been completed, and the
        student has not already completed the course.

        Args:
            completed_courses: Set of completed course IDs.
            semester: Semester being planned.

        Returns:
            A list of eligible Course objects.
        """
        return [
            course for course in self._courses.values()
            if course.course_id not in completed_courses
               and course.is_offered(semester)
               and course.prerequisites_met(completed_courses)
        ]