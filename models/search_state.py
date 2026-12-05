"""Immutable search states used during academic plan optimization."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchState:
    """Represent a partial academic plan during optimization.

    Attributes:
        semester_index: Position of the next semester in the
            planning timeline.
        completed_courses: Courses completed before the next
            semester, including previously scheduled courses.
        scheduled_semesters: Chronological history of course
            selections made during the search.
    """

    semester_index: int
    completed_courses: frozenset[str]
    scheduled_semesters: tuple[frozenset[str], ...] = ()

    def __post_init__(self) -> None:
        """Validate the structure and consistency of the search state.

        Raises:
            TypeError: If an attribute or course ID has an
                invalid type.
            ValueError: If the semester index, course IDs,
                or scheduling history are invalid.
        """
        if type(self.semester_index) is not int:
            raise TypeError(
                "Semester index must be an integer."
            )

        if self.semester_index < 0:
            raise ValueError(
                "Semester index cannot be negative."
            )

        if not isinstance(self.completed_courses, frozenset):
            raise TypeError(
                "Completed courses must be a frozenset."
            )

        if not isinstance(self.scheduled_semesters, tuple):
            raise TypeError(
                "Scheduled semesters must be a tuple."
            )

        for semester in self.scheduled_semesters:
            if not isinstance(semester, frozenset):
                raise TypeError(
                    "Each scheduled semester must be a frozenset."
                )

        # Each scheduling decision advances the timeline.
        if self.semester_index != len(self.scheduled_semesters):
            raise ValueError(
                "Semester index must match the scheduling history."
            )

        self._validate_course_ids(self.completed_courses)
        self._validate_scheduling_history()

    def advance(
        self,
        selected_courses: frozenset[str]
    ) -> "SearchState":
        """Create a new state after scheduling the current semester.

        The original state remains unchanged, allowing independent
        search branches to explore different course combinations.

        Args:
            selected_courses: Courses selected for the current
                semester.

        Returns:
            A new SearchState representing the next semester.

        Raises:
            TypeError: If selected courses is not a frozenset.
            ValueError: If a selected course has already been
                completed.
        """
        if not isinstance(selected_courses, frozenset):
            raise TypeError(
                "Selected courses must be a frozenset."
            )

        self._validate_course_ids(selected_courses)

        duplicate_courses = (
            selected_courses & self.completed_courses
        )

        if duplicate_courses:
            raise ValueError(
                "Selected courses have already been completed: "
                f"{sorted(duplicate_courses)}."
            )

        # Include newly scheduled courses in the completed set.
        new_completed_courses = (
            self.completed_courses | selected_courses
        )

        # Preserve previous scheduling decisions.
        new_scheduled_semesters = (
            self.scheduled_semesters + (selected_courses,)
        )

        return SearchState(
            semester_index=self.semester_index + 1,
            completed_courses=new_completed_courses,
            scheduled_semesters=new_scheduled_semesters
        )

    @staticmethod
    def _validate_course_ids(
        course_ids: frozenset[str]
    ) -> None:
        """Validate the course IDs contained in a collection.

        Args:
            course_ids: Collection of course IDs to validate.

        Raises:
            TypeError: If a course ID is not a string.
            ValueError: If a course ID is empty or contains
                leading or trailing whitespace.
        """
        for course_id in course_ids:
            if not isinstance(course_id, str):
                raise TypeError(
                    "Course IDs must be strings."
                )

            if not course_id.strip():
                raise ValueError(
                    "Course IDs cannot be empty."
                )

            if course_id != course_id.strip():
                raise ValueError(
                    "Course IDs cannot contain leading or "
                    "trailing whitespace."
                )

    def _validate_scheduling_history(self) -> None:
        """Validate consistency across scheduled semesters.

        Ensures that scheduled courses are not repeated and that
        every scheduled course appears in the completed courses.

        Raises:
            ValueError: If scheduling history contains duplicate
                courses or courses missing from completed courses.
        """
        seen_courses: set[str] = set()

        for semester in self.scheduled_semesters:
            self._validate_course_ids(semester)

            # Detect courses scheduled in previous semesters.
            duplicate_courses = seen_courses & semester

            if duplicate_courses:
                raise ValueError(
                    "Courses scheduled multiple times: "
                    f"{sorted(duplicate_courses)}."
                )

            seen_courses.update(semester)

        # Every previously scheduled course must be completed.
        missing_courses = (
            seen_courses - self.completed_courses
        )

        if missing_courses:
            raise ValueError(
                "Scheduled courses missing from completed courses: "
                f"{sorted(missing_courses)}."
            )