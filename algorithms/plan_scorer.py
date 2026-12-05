"""Calculate normalized academic plan optimization penalties."""

from models.academic_plan import AcademicPlan, SEMESTER_ORDER
from models.student import Student

from math import isfinite
from statistics import pstdev

from models.course_catalog import CourseCatalog

from models.plan_score import PlanScore

class PlanScorer:
    """Calculate individual penalties for academic plans."""

    @staticmethod
    def _get_semester_index(
        year: int,
        semester: str
    ) -> int:
        """Convert a semester into a chronological numerical index.

        Args:
            year: Calendar year of the semester.
            semester: Spring or Fall.

        Returns:
            A numerical index representing the semester.

        Raises:
            ValueError: If the year or semester is invalid.
        """
        semester = semester.strip().capitalize()

        if year <= 0:
            raise ValueError("Year must be positive.")

        if semester not in SEMESTER_ORDER:
            raise ValueError("Semester must be Fall or Spring.")

        return year * 2 + SEMESTER_ORDER[semester]

    @staticmethod
    def _calculate_semester_count(
        start_year: int,
        start_semester: str,
        end_year: int,
        end_semester: str
    ) -> int:
        """Calculate the inclusive number of semesters between two dates.

        Args:
            start_year: Calendar year of the starting semester.
            start_semester: Starting semester (Spring or Fall).
            end_year: Calendar year of the ending semester.
            end_semester: Ending semester (Spring or Fall).

        Returns:
            The number of semesters, including both endpoints.

        Raises:
            ValueError: If either date is invalid or the ending
                semester occurs before the starting semester.
        """
        start_index = PlanScorer._get_semester_index(
            start_year, start_semester
        )

        end_index = PlanScorer._get_semester_index(
            end_year, end_semester
        )

        if end_index < start_index:
            raise ValueError(
                "Ending semester cannot occur before "
                "the starting semester."
            )

        # Include both the starting and ending semesters.
        return end_index - start_index + 1

    def _calculate_early_graduation_penalty(
        self,
        plan: AcademicPlan,
        student: Student,
        start_year: int,
        start_semester: str
    ) -> float:
        """Calculate the penalty associated with graduation timing.

        The penalty represents the proportion of the available
        planning period required to complete an academic plan.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            start_year: Calendar year of the planning start.
            start_semester: Starting semester (Spring or Fall).

        Returns:
            A normalized penalty between 0 and 1. Lower values
            indicate earlier completion.

        Raises:
            ValueError: If the planning dates are invalid or
                the plan begins before the planning start date.
        """
        available_semesters = self._calculate_semester_count(
            start_year,
            start_semester,
            student.graduation_year,
            student.graduation_semester
        )

        first_semester = plan.get_first_semester()
        last_semester = plan.get_last_semester()

        # An empty plan requires no additional semesters.
        if first_semester is None or last_semester is None:
            return 0.0

        start_index = self._get_semester_index(
            start_year,
            start_semester
        )

        first_index = self._get_semester_index(
            first_semester.year,
            first_semester.semester
        )

        if first_index < start_index:
            raise ValueError(
                "Academic plan cannot begin before "
                "the planning start date."
            )

        elapsed_semesters = self._calculate_semester_count(
            start_year,
            start_semester,
            last_semester.year,
            last_semester.semester
        )

        # Keep the penalty normalized even if the deadline is exceeded.
        return min(1.0, elapsed_semesters / available_semesters)

    def _calculate_workload_balance_penalty(
        self,
        plan: AcademicPlan,
        student: Student
    ) -> float:
        """Calculate the penalty for uneven semester workloads.

        Population standard deviation measures the variation
        in semester credit loads. The result is normalized
        using the student's maximum semester credit limit.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.

        Returns:
            A normalized penalty between 0 and 1. Lower
            values indicate more balanced semester workloads.

        Raises:
            ValueError: If the maximum semester credit limit
                is not finite and positive.
        """
        max_credits = student.max_credits_per_semester

        if not isfinite(max_credits) or max_credits <= 0:
            raise ValueError(
                "Maximum semester credits must be "
                "finite and positive."
            )

        semesters = plan.get_all_semesters()

        # Variation cannot exist with fewer than two semesters.
        if len(semesters) < 2:
            return 0.0

        credit_loads = [
            semester.get_total_credits()
            for semester in semesters
        ]

        standard_deviation = pstdev(credit_loads)

        # Normalize against the maximum possible variation
        # for credit loads between zero and max_credits.
        penalty = 2 * standard_deviation / max_credits

        return min(1.0, penalty)

    def _calculate_unnecessary_courses_penalty(
        self,
        plan: AcademicPlan,
        student: Student,
        catalog: CourseCatalog
    ) -> float:
        """Calculate the penalty associated with additional coursework.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            catalog: Available course catalog.

        Returns:
            A normalized penalty between 0 and 1. Lower values
            favor plans requiring fewer additional courses.

        Raises:
            ValueError: If the plan contains unknown courses.
        """
        remaining_courses, newly_planned_courses = (
            self._get_course_sets(plan, student, catalog)
        )

        if not remaining_courses:
            return 0.0

        return len(newly_planned_courses) / len(remaining_courses)

    @staticmethod
    def _calculate_total_credits(
        course_ids: set[str],
        catalog: CourseCatalog
    ) -> float:
        """Calculate the total credits for a set of courses.

        Args:
            course_ids: IDs of courses to include.
            catalog: Catalog containing the courses.

        Returns:
            The combined credit value of the courses.

        Raises:
            ValueError: If a course does not exist or contains
                an invalid credit value.
        """
        total_credits = 0.0

        for course_id in course_ids:
            course = catalog.get_course(course_id)

            if course is None:
                raise ValueError(
                    f"Course {course_id} does not exist in catalog."
                )

            if not isfinite(course.credits) or course.credits < 0:
                raise ValueError(
                    f"Course {course_id} contains invalid credits."
                )

            total_credits += course.credits

        return total_credits

    def _calculate_unnecessary_credits_penalty(
        self,
        plan: AcademicPlan,
        student: Student,
        catalog: CourseCatalog
    ) -> float:
        """Calculate the penalty associated with additional credits.

        The penalty measures the proportion of remaining catalog
        credits included in the academic plan.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            catalog: Available course catalog.

        Returns:
            A normalized penalty between 0 and 1. Lower values
            favor plans requiring fewer additional credits.

        Raises:
            ValueError: If a course is unknown or contains
                an invalid credit value.
        """
        remaining_courses, newly_planned_courses = (
            self._get_course_sets(plan, student, catalog)
        )

        remaining_credits = self._calculate_total_credits(
            remaining_courses,
            catalog
        )

        planned_credits = self._calculate_total_credits(
            newly_planned_courses,
            catalog
        )

        # Avoid division by zero when no credits remain.
        if remaining_credits == 0:
            return 0.0

        return min(1.0, planned_credits / remaining_credits)

    def _calculate_heavy_workload_penalty(
        self,
        plan: AcademicPlan,
        student: Student
    ) -> float:
        """Calculate the penalty associated with heavy semester workloads.

        Each semester's credit utilization is squared to penalize
        heavier workloads more strongly. The final penalty is the
        average squared utilization across all scheduled semesters.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.

        Returns:
            A normalized penalty between 0 and 1. Lower values
            favor plans with lighter semester workloads.

        Raises:
            ValueError: If maximum semester credits are invalid
                or a semester contains an invalid credit total.
        """
        max_credits = student.max_credits_per_semester

        if not isfinite(max_credits) or max_credits <= 0:
            raise ValueError(
                "Maximum semester credits must be finite and positive."
            )

        semesters = plan.get_all_semesters()

        if not semesters:
            return 0.0

        total_penalty = 0.0

        for semester in semesters:
            credits = semester.get_total_credits()

            if not isfinite(credits) or credits < 0:
                raise ValueError(
                    "Semester credits must be finite and nonnegative."
                )

            # Cap utilization to keep the penalty normalized.
            utilization = min(1.0, credits / max_credits)

            # Squaring places greater emphasis on heavy workloads.
            total_penalty += utilization ** 2

        return total_penalty / len(semesters)

    def _calculate_graduation_date_penalty(
        self,
        plan: AcademicPlan,
        student: Student,
        start_year: int,
        start_semester: str
    ) -> float:
        """Calculate the penalty for deviating from the graduation date.

        The penalty measures the distance between the academic
        plan's final semester and the student's desired graduation
        semester relative to the available planning timeline.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            start_year: Starting year of the planning period.
            start_semester: Starting semester of the planning period.

        Returns:
            A normalized penalty between 0 and 1. Lower values
            favor graduation near the desired graduation date.

        Raises:
            ValueError: If planning dates are invalid or the plan
                begins before the planning start date.
        """
        available_semesters = self._calculate_semester_count(
            start_year,
            start_semester,
            student.graduation_year,
            student.graduation_semester
        )

        first_semester = plan.get_first_semester()
        last_semester = plan.get_last_semester()

        # An empty plan requires no additional semesters.
        if first_semester is None or last_semester is None:
            return 1.0

        start_index = self._get_semester_index(
            start_year,
            start_semester
        )

        first_index = self._get_semester_index(
            first_semester.year,
            first_semester.semester
        )

        if first_index < start_index:
            raise ValueError(
                "Academic plan cannot begin before the planning start date."
            )

        desired_index = self._get_semester_index(
            student.graduation_year,
            student.graduation_semester
        )

        actual_index = self._get_semester_index(
            last_semester.year,
            last_semester.semester
        )

        # Measure the distance regardless of its direction.
        semester_distance = abs(desired_index - actual_index)

        return min(
            1.0,
            semester_distance / available_semesters
        )

    @staticmethod
    def _get_course_sets(
        plan: AcademicPlan,
        student: Student,
        catalog: CourseCatalog
    ) -> tuple[set[str], set[str]]:
        """Retrieve remaining and newly planned course IDs.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            catalog: Available course catalog.

        Returns:
            A tuple containing remaining catalog course IDs
            and newly planned course IDs, respectively.

        Raises:
            ValueError: If the plan contains unknown courses.
        """
        catalog_course_ids = {
            course.course_id
            for course in catalog.get_all_courses()
        }

        planned_course_ids = plan.get_all_course_ids()

        unknown_courses = planned_course_ids - catalog_course_ids

        if unknown_courses:
            raise ValueError(
                f"Academic plan contains unknown courses: "
                f"{sorted(unknown_courses)}."
            )

        remaining_courses = (
            catalog_course_ids - student.completed_courses
        )

        newly_planned_courses = (
            planned_course_ids - student.completed_courses
        )

        return remaining_courses, newly_planned_courses

    def score_plan(
        self,
        plan: AcademicPlan,
        student: Student,
        catalog: CourseCatalog,
        start_year: int,
        start_semester: str
    ) -> PlanScore:
        """Calculate all optimization penalties for an academic plan.

        This method combines the six individual scoring objectives
        into a single PlanScore object. Optimization preferences
        can then be applied to calculate a weighted score.

        Args:
            plan: Academic plan being evaluated.
            student: Student associated with the academic plan.
            catalog: Available course catalog.
            start_year: Starting year of the planning period.
            start_semester: Starting semester of the planning period.

        Returns:
            A PlanScore containing all six normalized penalties.

        Raises:
            ValueError: If the plan belongs to a different student
                or contains invalid scoring data.
        """
        if plan.student_id != student.student_id:
            raise ValueError(
                "Academic plan does not belong to the student."
            )

        return PlanScore(
            early_graduation_penalty=(
                self._calculate_early_graduation_penalty(
                    plan,
                    student,
                    start_year,
                    start_semester
                )
            ),
            workload_balance_penalty=(
                self._calculate_workload_balance_penalty(
                    plan,
                    student
                )
            ),
            unnecessary_courses_penalty=(
                self._calculate_unnecessary_courses_penalty(
                    plan,
                    student,
                    catalog
                )
            ),
            unnecessary_credits_penalty=(
                self._calculate_unnecessary_credits_penalty(
                    plan,
                    student,
                    catalog
                )
            ),
            heavy_workload_penalty=(
                self._calculate_heavy_workload_penalty(
                    plan,
                    student
                )
            ),
            graduation_date_penalty=(
                self._calculate_graduation_date_penalty(
                    plan,
                    student,
                    start_year,
                    start_semester
                )
            )
        )