"""Defines a multi-semester academic plan."""

from models.semester_plan import SemesterPlan

SEMESTER_ORDER = {
    "Spring": 0,
    "Fall": 1
}

class AcademicPlan:
    """Represents a proposed academic plan for a student.

    Attributes:
        plan_id: Unique identifier of the academic plan.
        student_id: Identifier of the associated student.
        _semesters: Dictionary mapping year and semester
            pairs to SemesterPlan objects.
    """

    def __init__(
        self,
        plan_id: str,
        student_id: str
    ) -> None:
        """Initialize an empty academic plan.

        Args:
            plan_id: Unique identifier of the academic plan.
            student_id: Identifier of the associated student.

        Raises:
            ValueError: If the plan ID or student ID is empty.
        """
        plan_id = plan_id.strip()
        student_id = student_id.strip()

        if not plan_id:
            raise ValueError("Plan ID cannot be empty.")

        if not student_id:
            raise ValueError("Student ID cannot be empty.")

        self.plan_id = plan_id
        self.student_id = student_id
        self._semesters: dict[tuple[int, str], SemesterPlan] = {}

    @staticmethod
    def _semester_sort_key(
        semester_plan: SemesterPlan
    ) -> tuple[int, int]:
        """Generate a chronological sorting key for a semester.

        Args:
            semester_plan: Semester plan being evaluated.

        Returns:
            A tuple containing the year and numerical semester order.
        """
        return (
            semester_plan.year,
            SEMESTER_ORDER[semester_plan.semester]
        )

    def get_all_semesters(self) -> list[SemesterPlan]:
        """Retrieve all semester plans in chronological order.

        Returns:
            A list of semester plans ordered from earliest
            to latest.
        """
        return sorted(
            self._semesters.values(),
            key=self._semester_sort_key
        )

    def add_semester(self, semester_plan: SemesterPlan) -> None:
        """Add a semester to the academic plan.

        Args:
            semester_plan: Semester plan to add.

        Raises:
            TypeError: If the provided object is not a SemesterPlan.
            ValueError: If the semester already exists.
        """
        if not isinstance(semester_plan, SemesterPlan):
            raise TypeError(
                "Semester must be a SemesterPlan object."
            )

        key = (semester_plan.year, semester_plan.semester)

        if key in self._semesters:
            raise ValueError(
                f"{semester_plan.semester} {semester_plan.year} "
                "already exists in the academic plan."
            )

        self._semesters[key] = semester_plan

    def contains_semester(
        self,
        year: int,
        semester: str
    ) -> bool:
        """Determine whether a semester exists in the academic plan.

        Args:
            year: Calendar year of the semester.
            semester: Academic semester.

        Returns:
            True if the semester exists, otherwise False.
        """
        semester = semester.strip().capitalize()
        key = (year, semester)

        return key in self._semesters

    def get_semester(
        self,
        year: int,
        semester: str
    ) -> SemesterPlan | None:
        """Retrieve a semester from the academic plan.

        Args:
            year: Calendar year of the semester.
            semester: Academic semester.

        Returns:
            The matching SemesterPlan, or None if not found.
        """
        semester = semester.strip().capitalize()
        key = (year, semester)

        return self._semesters.get(key)

    def remove_semester(
        self,
        year: int,
        semester: str
    ) -> bool:
        """Remove a semester from the academic plan.

        Args:
            year: Calendar year of the semester.
            semester: Academic semester.

        Returns:
            True if the semester was removed, otherwise False.
        """
        semester = semester.strip().capitalize()
        key = (year, semester)

        if key not in self._semesters:
            return False

        del self._semesters[key]
        return True

    def get_semester_count(self) -> int:
        """Count the semesters in the academic plan.

        Returns:
            Number of planned semesters.
        """
        return len(self._semesters)

    def get_total_credits(self) -> float:
        """Calculate the total credits across all planned semesters.

        Returns:
            Total number of planned credits.
        """
        return sum(
            (
                semester.get_total_credits()
                for semester in self._semesters.values()
            ),
            0.0
        )

    def get_all_course_ids(self) -> set[str]:
        """Retrieve all unique course IDs in the academic plan.

        Returns:
            Set of course identifiers across all planned semesters.
        """
        course_ids: set[str] = set()

        for semester in self._semesters.values():
            for course in semester.get_all_courses():
                course_ids.add(course.course_id)

        return course_ids

    def contains_course(self, course_id: str) -> bool:
        """Determine whether a course is scheduled in the academic plan.

        Args:
            course_id: Identifier of the course to locate.

        Returns:
            True if the course is scheduled in any semester,
            otherwise False.
        """
        return any(
            semester.contains_course(course_id)
            for semester in self._semesters.values()
        )

    def get_course_semester(
        self,
        course_id: str
    ) -> SemesterPlan | None:
        """Find the earliest semester containing a course.

        Args:
            course_id: Identifier of the course to locate.

        Returns:
            The earliest SemesterPlan containing the course,
            or None if the course is not scheduled.
        """
        for semester in self.get_all_semesters():
            if semester.contains_course(course_id):
                return semester

        return None

    def get_first_semester(self) -> SemesterPlan | None:
        """Retrieve the earliest semester in the academic plan.

        Returns:
            The earliest SemesterPlan, or None if the plan
            contains no semesters.
        """
        return min(
            self._semesters.values(),
            key=self._semester_sort_key,
            default=None
        )

    def get_last_semester(self) -> SemesterPlan | None:
        """Retrieve the latest semester in the academic plan.

        Returns:
            The latest SemesterPlan, or None if the plan
            contains no semesters.
        """
        return max(
            self._semesters.values(),
            key=self._semester_sort_key,
            default=None
        )

    def get_courses_before_semester(
        self,
        year: int,
        semester: str
    ) -> set[str]:
        """Retrieve courses scheduled before a specified semester.

        Args:
            year: Calendar year of the target semester.
            semester: Academic semester of the target.

        Returns:
            Set of course IDs scheduled strictly before
            the target semester.

        Raises:
            ValueError: If the year or semester is invalid.
        """
        semester = semester.strip().capitalize()

        if year <= 0:
            raise ValueError("Year must be positive.")

        if semester not in SEMESTER_ORDER:
            raise ValueError("Semester must be Fall or Spring.")

        target_key = (year, SEMESTER_ORDER[semester])
        course_ids: set[str] = set()

        for semester_plan in self._semesters.values():
            current_key = self._semester_sort_key(semester_plan)

            # Only earlier semesters can satisfy prerequisites.
            if current_key < target_key:
                for course in semester_plan.get_all_courses():
                    course_ids.add(course.course_id)

        return course_ids