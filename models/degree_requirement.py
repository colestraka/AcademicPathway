"""Defines academic degree requirements and their evaluation interface."""

from abc import ABC, abstractmethod

from models.student import Student
from models.course_catalog import CourseCatalog
from math import isfinite

class DegreeRequirement(ABC):
    """Abstract base class for academic degree requirements.

    Provides shared attributes and defines the interface that
    concrete degree requirement classes must implement.

    Attributes:
        requirement_id: Unique identifier of the requirement.
        name: Name of the requirement.
        description: Explanation of the requirement.
    """

    def __init__(
        self,
        requirement_id: str,
        name: str,
        description: str = ""
    ) -> None:
        """Initialize the shared degree requirement attributes.

        Args:
            requirement_id: Unique identifier of the requirement.
            name: Name of the requirement.
            description: Optional explanation of the requirement.

        Raises:
            ValueError: If the requirement ID or name is empty.
        """
        requirement_id = requirement_id.strip()
        name = name.strip()

        if not requirement_id:
            raise ValueError("Requirement ID cannot be empty.")

        if not name:
            raise ValueError("Requirement name cannot be empty.")

        self.requirement_id = requirement_id
        self.name = name
        self.description = description.strip()

    @abstractmethod
    def is_satisfied(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> bool:
        """Determine whether a student satisfies the requirement.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course information.

        Returns:
            True if the requirement is satisfied, otherwise False.
        """
        pass

    @abstractmethod
    def validate(self, catalog: CourseCatalog) -> None:
        """Validate the requirement against the course catalog.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If the requirement is invalid or impossible
                to satisfy based on the catalog.
        """
        pass

    def _validate_course_ids(
        self,
        course_ids: set[str],
        catalog: CourseCatalog
    ) -> None:
        """Verify that all specified courses exist in the catalog.

        Args:
            course_ids: Course identifiers to validate.
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If any course IDs are missing from the catalog.
        """
        missing_courses = {
            course_id
            for course_id in course_ids
            if not catalog.contains_course(course_id)
        }

        if missing_courses:
            raise ValueError(
                f"Requirement {self.requirement_id} references "
                f"missing courses: {sorted(missing_courses)}."
            )


class RequiredCourseRequirement(DegreeRequirement):
    """Represents a requirement to complete all specified courses.

    Attributes:
        required_courses: Set of course IDs that must be completed.
    """

    def __init__(
        self,
        requirement_id: str,
        name: str,
        required_courses: set[str],
        description: str = ""
    ) -> None:
        """Initialize a required course requirement.

        Args:
            requirement_id: Unique identifier of the requirement.
            name: Name of the requirement.
            required_courses: Course IDs required for completion.
            description: Optional explanation of the requirement.

        Raises:
            ValueError: If the requirement ID or name is empty,
                or no required courses are provided.
        """
        super().__init__(requirement_id, name, description)

        if not required_courses:
            raise ValueError(
                "At least one required course must be provided."
            )

        self.required_courses = required_courses.copy()

    def is_satisfied(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> bool:
        """Determine whether all required courses are completed.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Course catalog, unused for this requirement type.

        Returns:
            True if all required courses have been completed,
            otherwise False.
        """
        return self.required_courses.issubset(
            student.completed_courses
        )

    def validate(self, catalog: CourseCatalog) -> None:
        """Validate all required courses against the catalog.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If any required courses are missing.
        """
        self._validate_course_ids(
            self.required_courses,
            catalog
        )

class ElectiveRequirement(DegreeRequirement):
    """Represents a requirement to complete a minimum number of electives.

    Attributes:
        eligible_courses: Set of course IDs that satisfy the requirement.
        min_courses: Minimum number of eligible courses required.
    """

    def __init__(
        self,
        requirement_id: str,
        name: str,
        eligible_courses: set[str],
        min_courses: int,
        description: str = ""
    ) -> None:
        """Initialize an elective course requirement.

        Args:
            requirement_id: Unique identifier of the requirement.
            name: Name of the requirement.
            eligible_courses: Courses eligible for the requirement.
            min_courses: Minimum number of eligible courses required.
            description: Optional explanation of the requirement.

        Raises:
            ValueError: If the requirement ID or name is empty,
                no eligible courses are provided, or the minimum
                course count is invalid.
        """
        super().__init__(requirement_id, name, description)

        if not eligible_courses:
            raise ValueError(
                "At least one eligible course must be provided."
            )

        if min_courses <= 0:
            raise ValueError(
                "Minimum course count must be positive."
            )

        if min_courses > len(eligible_courses):
            raise ValueError(
                "Minimum course count cannot exceed "
                "the number of eligible courses."
            )

        self.eligible_courses = eligible_courses.copy()
        self.min_courses = min_courses

    def is_satisfied(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> bool:
        """Determine whether enough eligible courses are completed.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Course catalog, unused for this requirement type.

        Returns:
            True if the minimum course count is satisfied,
            otherwise False.
        """
        matching_courses = (
            self.eligible_courses & student.completed_courses
        )

        return len(matching_courses) >= self.min_courses

    def validate(self, catalog: CourseCatalog) -> None:
        """Validate all eligible elective courses against the catalog.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If any eligible courses are missing.
        """
        self._validate_course_ids(
            self.eligible_courses,
            catalog
        )


class CreditRequirement(DegreeRequirement):
    """Represents a requirement to complete a minimum number of credits.

    Attributes:
        eligible_courses: Set of course IDs eligible for the requirement.
        min_credits: Minimum number of eligible credits required.
    """

    def __init__(
        self,
        requirement_id: str,
        name: str,
        eligible_courses: set[str],
        min_credits: float,
        description: str = ""
    ) -> None:
        """Initialize a credit requirement.

        Args:
            requirement_id: Unique identifier of the requirement.
            name: Name of the requirement.
            eligible_courses: Courses eligible for the requirement.
            min_credits: Minimum number of credits required.
            description: Optional explanation of the requirement.

        Raises:
            ValueError: If the requirement ID or name is empty,
                no eligible courses are provided, or the minimum
                credit value is invalid.
        """
        super().__init__(requirement_id, name, description)

        if not eligible_courses:
            raise ValueError(
                "At least one eligible course must be provided."
            )

        if not isfinite(min_credits) or min_credits <= 0:
            raise ValueError(
                "Minimum credits must be finite and positive."
            )

        self.eligible_courses = eligible_courses.copy()
        self.min_credits = min_credits

    def is_satisfied(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> bool:
        """Determine whether enough eligible credits are completed.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course credit information.

        Returns:
            True if the minimum credit requirement is satisfied,
            otherwise False.

        Raises:
            ValueError: If a matching course is missing from the catalog.
        """
        matching_courses = (
            self.eligible_courses & student.completed_courses
        )

        total_credits = 0.0

        for course_id in matching_courses:
            course = catalog.get_course(course_id)

            # Prevent inaccurate totals from missing course records.
            if course is None:
                raise ValueError(
                    f"Course {course_id} does not exist in catalog."
                )

            total_credits += course.credits

        return total_credits >= self.min_credits

    def validate(self, catalog: CourseCatalog) -> None:
        """Validate eligible courses and available credits.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If eligible courses are missing or the
                minimum credits exceed the available credits.
        """
        self._validate_course_ids(
            self.eligible_courses,
            catalog
        )

        available_credits = 0.0

        for course_id in self.eligible_courses:
            course = catalog.get_course(course_id)

            if course is None:
                raise ValueError(
                    f"Course {course_id} does not exist in catalog."
                )

            available_credits += course.credits

        if self.min_credits > available_credits:
            raise ValueError(
                f"Requirement {self.requirement_id} requires "
                f"{self.min_credits} credits, but only "
                f"{available_credits} credits are available."
            )

