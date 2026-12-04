"""Generates academic plans using course scheduling algorithms."""

from algorithms.prerequisite_graph import PrerequisiteGraph
from algorithms.plan_validator import PlanValidator
from models.course_catalog import CourseCatalog
from models.academic_plan import AcademicPlan, SEMESTER_ORDER

from models.student import Student
from models.degree_program import DegreeProgram
from models.degree_requirement import (
    DegreeRequirement,
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)

from models.course import Course
from models.semester_plan import SemesterPlan
from copy import copy
from models.plan_generation_result import PlanGenerationResult


class PlanGenerator:
    """Generates multi-semester academic plans.

    Attributes:
        catalog: Course catalog used for academic planning.
        graph: Graph representing prerequisite relationships.
        validator: Validator used to evaluate generated plans.
    """

    def __init__(self, catalog: CourseCatalog) -> None:
        """Initialize an academic plan generator.

        Args:
            catalog: Course catalog used for planning.

        Raises:
            TypeError: If the catalog is not a CourseCatalog.
            ValueError: If the prerequisite graph is invalid
                or contains a cycle.
        """
        if not isinstance(catalog, CourseCatalog):
            raise TypeError(
                "Catalog must be a CourseCatalog object."
            )

        self.catalog = catalog
        self.graph = PrerequisiteGraph(catalog)

        if self.graph.has_cycle():
            raise ValueError(
                "Prerequisite graph contains a cycle."
            )

        self.validator = PlanValidator(catalog)

    @staticmethod
    def _generate_semester_dates(
        start_year: int,
        start_semester: str,
        end_year: int,
        end_semester: str
    ) -> list[tuple[int, str]]:
        """Generate chronological semester dates within a date range.

        Args:
            start_year: First year of academic planning.
            start_semester: First semester of academic planning.
            end_year: Final year of academic planning.
            end_semester: Final semester of academic planning.

        Returns:
            Chronologically ordered semester dates, including
            both the starting and ending semesters.

        Raises:
            ValueError: If the date range or semesters are invalid.
        """
        start_semester = start_semester.strip().capitalize()
        end_semester = end_semester.strip().capitalize()

        if start_year <= 0 or end_year <= 0:
            raise ValueError("Years must be positive.")

        if start_semester not in SEMESTER_ORDER:
            raise ValueError("Invalid starting semester.")

        if end_semester not in SEMESTER_ORDER:
            raise ValueError("Invalid ending semester.")

        start_key = (
            start_year, SEMESTER_ORDER[start_semester]
        )
        end_key = (
            end_year, SEMESTER_ORDER[end_semester]
        )

        if start_key > end_key:
            raise ValueError(
                "Starting semester cannot occur after "
                "the ending semester."
            )

        semester_dates: list[tuple[int, str]] = []

        year = start_year
        semester = start_semester

        # Advance chronologically through the graduation semester.
        while (year, SEMESTER_ORDER[semester]) <= end_key:
            semester_dates.append((year, semester))

            if semester == "Fall":
                year += 1
                semester = "Spring"
            else:
                semester = "Fall"

        return semester_dates

    def _get_unsatisfied_requirements(
            self,
            student: Student,
            programs: list[DegreeProgram]
    ) -> list[DegreeRequirement]:
        """Retrieve unsatisfied requirements across degree programs.

        Args:
            student: Student whose requirements are evaluated.
            programs: Degree programs to evaluate.

        Returns:
            List of unsatisfied degree requirements across
            all supplied programs.
        """
        unsatisfied_requirements: list[DegreeRequirement] = []

        for program in programs:
            remaining = program.get_unsatisfied_requirements(
                student, self.catalog
            )

            unsatisfied_requirements.extend(remaining)

        return unsatisfied_requirements

    def _get_mandatory_courses(
        self,
        student: Student,
        programs: list[DegreeProgram]
    ) -> set[str]:
        """Retrieve incomplete mandatory courses across degree programs.

        Args:
            student: Student whose requirements are evaluated.
            programs: Degree programs to evaluate.

        Returns:
            Set of explicitly required course IDs that the
            student has not yet completed.
        """
        mandatory_courses: set[str] = set()

        requirements = self._get_unsatisfied_requirements(
            student, programs
        )

        for requirement in requirements:
            if isinstance(requirement, RequiredCourseRequirement):
                # Exclude courses the student has already completed.
                missing_courses = (
                    requirement.required_courses
                    - student.completed_courses
                )

                mandatory_courses.update(missing_courses)

        return mandatory_courses

    def _resolve_prerequisites(
        self,
        target_courses: set[str],
        completed_courses: set[str]
    ) -> set[str]:
        """Expand target courses to include missing prerequisites.

        Args:
            target_courses: Course IDs selected for academic planning.
            completed_courses: Course IDs already completed by the student.

        Returns:
            Set of incomplete target courses and their missing
            direct and indirect prerequisites.

        Raises:
            ValueError: If an incomplete target course does not
                exist in the prerequisite graph.
        """
        remaining_targets = target_courses - completed_courses

        resolved_courses = remaining_targets.copy()

        for course_id in remaining_targets:
            prerequisites = self.graph.get_all_prerequisites(
                course_id
            )

            resolved_courses.update(prerequisites)

        return resolved_courses - completed_courses

    def _get_candidate_courses(
        self,
        student: Student,
        programs: list[DegreeProgram]
    ) -> set[str]:
        """Retrieve candidate courses for unsatisfied optional requirements.

        Args:
            student: Student whose requirements are evaluated.
            programs: Degree programs to evaluate.

        Returns:
            Set of incomplete course IDs eligible to satisfy
            unsatisfied elective or credit requirements.
        """
        candidate_courses: set[str] = set()

        requirements = self._get_unsatisfied_requirements(
            student, programs
        )

        for requirement in requirements:
            if isinstance(
                requirement,
                (ElectiveRequirement, CreditRequirement)
            ):
                candidate_courses.update(
                    requirement.eligible_courses
                )

        # Exclude courses the student has already completed.
        return candidate_courses - student.completed_courses

    @staticmethod
    def _calculate_elective_contribution(
        requirement: ElectiveRequirement,
        completed_courses: set[str],
        new_courses: set[str]
    ) -> float:
        """Calculate progress toward a remaining elective requirement.

        Args:
            requirement: Elective requirement being evaluated.
            completed_courses: IDs of previously completed courses.
            new_courses: IDs of newly proposed courses.

        Returns:
            Normalized contribution between 0.0 and 1.0.
            Returns 0.0 if the requirement is already satisfied.
        """
        matching_courses = (
            requirement.eligible_courses & completed_courses
        )

        remaining_count = (
            requirement.min_courses - len(matching_courses)
        )

        # Avoid division by zero for satisfied requirements.
        if remaining_count <= 0:
            return 0.0

        new_matching_courses = (
            requirement.eligible_courses
            & (new_courses - completed_courses)
        )

        # Prevent excess courses from inflating the score.
        return min(
            1.0,
            len(new_matching_courses) / remaining_count
        )

    @staticmethod
    def _calculate_required_contribution(
        requirement: RequiredCourseRequirement,
        completed_courses: set[str],
        new_courses: set[str]
    ) -> float:
        """Calculate progress toward a remaining required course requirement.

        Args:
            requirement: Required course requirement being evaluated.
            completed_courses: IDs of previously completed courses.
            new_courses: IDs of newly proposed courses.

        Returns:
            Normalized contribution between 0.0 and 1.0.
            Returns 0.0 if the requirement is already satisfied.
        """
        missing_courses = (
            requirement.required_courses - completed_courses
        )

        # Avoid division by zero for satisfied requirements.
        if not missing_courses:
            return 0.0

        new_matching_courses = missing_courses & new_courses

        return len(new_matching_courses) / len(missing_courses)

    def _calculate_total_credits(
        self,
        course_ids: set[str]
    ) -> float:
        """Calculate the total credits associated with course IDs.

        Args:
            course_ids: IDs of courses whose credits are summed.

        Returns:
            Total credit value of the specified courses.

        Raises:
            ValueError: If a course does not exist in the catalog.
        """
        total_credits = 0.0

        for course_id in course_ids:
            course = self.catalog.get_course(course_id)

            if course is None:
                raise ValueError(
                    f"Course {course_id} does not exist in catalog."
                )

            total_credits += course.credits

        return total_credits

    def _calculate_credit_contribution(
        self,
        requirement: CreditRequirement,
        completed_courses: set[str],
        new_courses: set[str]
    ) -> float:
        """Calculate progress toward a remaining credit requirement.

        Args:
            requirement: Credit requirement being evaluated.
            completed_courses: IDs of previously completed courses.
            new_courses: IDs of newly proposed courses.

        Returns:
            Normalized contribution between 0.0 and 1.0.
            Returns 0.0 if the requirement is already satisfied.

        Raises:
            ValueError: If a matching course does not exist in the catalog.
        """
        matching_courses = (
            requirement.eligible_courses & completed_courses
        )

        completed_credits = self._calculate_total_credits(
            matching_courses
        )

        remaining_credits = (
            requirement.min_credits - completed_credits
        )

        # Avoid division by zero for satisfied requirements.
        if remaining_credits <= 0:
            return 0.0

        new_matching_courses = (
            requirement.eligible_courses
            & (new_courses - completed_courses)
        )

        new_credits = self._calculate_total_credits(
            new_matching_courses
        )

        # Prevent excess credits from inflating the score.
        return min(1.0, new_credits / remaining_credits)

    def _calculate_requirement_contribution(
        self,
        requirement: DegreeRequirement,
        completed_courses: set[str],
        new_courses: set[str]
    ) -> float:
        """Calculate contribution toward a degree requirement.

        Args:
            requirement: Degree requirement being evaluated.
            completed_courses: IDs of previously completed courses.
            new_courses: IDs of newly proposed courses.

        Returns:
            Normalized contribution between 0.0 and 1.0.

        Raises:
            TypeError: If the requirement type is unsupported.
        """
        if isinstance(requirement, RequiredCourseRequirement):
            return self._calculate_required_contribution(
                requirement,
                completed_courses,
                new_courses
            )

        elif isinstance(requirement, ElectiveRequirement):
            return self._calculate_elective_contribution(
                requirement,
                completed_courses,
                new_courses
            )

        elif isinstance(requirement, CreditRequirement):
            return self._calculate_credit_contribution(
                requirement,
                completed_courses,
                new_courses
            )

        raise TypeError(
            f"Unsupported requirement type: "
            f"{type(requirement).__name__}."
        )

    def _calculate_course_score(
        self,
        course_id: str,
        completed_courses: set[str],
        requirements: list[DegreeRequirement]
    ) -> float:
        """Calculate the academic benefit of selecting a course.

        The score measures normalized requirement contributions
        relative to the number of additional courses introduced,
        including prerequisite dependencies.

        Args:
            course_id: ID of the candidate course.
            completed_courses: IDs of completed or already selected
                courses.
            requirements: Degree requirements being evaluated.

        Returns:
            Academic benefit per additional course. Returns 0.0
            if no additional courses are needed.

        Raises:
            ValueError: If a required course does not exist.
            TypeError: If a requirement type is unsupported.
        """
        new_courses = self._resolve_prerequisites(
            {course_id},
            completed_courses
        )

        # Avoid division by zero for already completed courses.
        if not new_courses:
            return 0.0

        total_contribution = 0.0

        for requirement in requirements:
            contribution = self._calculate_requirement_contribution(
                requirement,
                completed_courses,
                new_courses
            )

            total_contribution += contribution

        # Penalize candidates that introduce additional coursework.
        return total_contribution / len(new_courses)

    def _select_best_course(
        self,
        candidate_courses: set[str],
        completed_courses: set[str],
        requirements: list[DegreeRequirement]
    ) -> str | None:
        """Select the highest-scoring candidate course.

        Candidates with identical scores are resolved
        deterministically using alphabetical course ID order.

        Args:
            candidate_courses: IDs of courses being considered.
            completed_courses: IDs of completed or selected courses.
            requirements: Degree requirements being evaluated.

        Returns:
            ID of the highest-scoring candidate, or None if
            no candidate provides a positive contribution.
        """
        best_course: str | None = None
        best_score = 0.0

        # Sort candidates to ensure deterministic tie-breaking.
        for course_id in sorted(candidate_courses):
            score = self._calculate_course_score(
                course_id,
                completed_courses,
                requirements
            )

            if score > best_score:
                best_course = course_id
                best_score = score

        return best_course

    def _select_target_courses(
        self,
        student: Student,
        programs: list[DegreeProgram]
    ) -> set[str]:
        """Select courses needed to satisfy degree requirements.

        Mandatory courses and their prerequisites are selected
        first. Remaining requirements are satisfied using a
        greedy course selection algorithm.

        Args:
            student: Student for whom courses are being selected.
            programs: Degree programs the student must satisfy.

        Returns:
            Set of additional course IDs selected to satisfy
            the student's degree requirements.

        Raises:
            ValueError: If a program is invalid or the algorithm
                cannot satisfy the remaining requirements.
        """
        # Validate program definitions before selecting courses.
        for program in programs:
            program.validate(self.catalog)

        mandatory_courses = self._get_mandatory_courses(
            student,
            programs
        )

        selected_courses = self._resolve_prerequisites(
            mandatory_courses,
            student.completed_courses
        )

        # Simulate academic progress without modifying the student.
        projected_student = copy(student)
        projected_student.completed_courses = (
            student.completed_courses | selected_courses
        )

        while True:
            remaining_requirements = (
                self._get_unsatisfied_requirements(
                    projected_student,
                    programs
                )
            )

            # Stop once every degree requirement is satisfied.
            if not remaining_requirements:
                return selected_courses

            candidate_courses = self._get_candidate_courses(
                projected_student,
                programs
            )

            best_course = self._select_best_course(
                candidate_courses,
                projected_student.completed_courses,
                remaining_requirements
            )

            # Prevent an infinite loop when no progress is possible.
            if best_course is None:
                raise ValueError(
                    "Unable to satisfy remaining degree "
                    "requirements using greedy course selection."
                )

            new_courses = self._resolve_prerequisites(
                {best_course},
                projected_student.completed_courses
            )

            selected_courses.update(new_courses)

            # Recalculate projected progress before the next iteration.
            projected_student.completed_courses.update(
                new_courses
            )

    def _calculate_dependency_priority(
        self,
        course_id: str,
        remaining_courses: set[str]
    ) -> int:
        """Calculate a course's priority based on its dependents.

        Only downstream dependent courses that remain in the
        student's target course set contribute to the priority.

        Args:
            course_id: ID of the course being evaluated.
            remaining_courses: IDs of target courses that have
                not yet been scheduled.

        Returns:
            Number of remaining courses that directly or
            indirectly depend on the given course.

        Raises:
            ValueError: If the course does not exist in the
                prerequisite graph.
        """
        dependents = self.graph.get_all_dependents(course_id)

        # Ignore dependencies outside the remaining target set.
        relevant_dependents = dependents & remaining_courses

        return len(relevant_dependents)

    def _calculate_availability_priority(
        self,
        course_id: str
    ) -> float:
        """Calculate scheduling priority based on course availability.

        Courses offered during fewer semesters receive higher
        priority because missing an offering may delay graduation.

        Args:
            course_id: ID of the course being evaluated.

        Returns:
            Inverse of the number of semesters in which the
            course is offered, or 0.0 if it is never offered
            during a supported semester.

        Raises:
            ValueError: If the course does not exist in the catalog.
        """
        course = self.catalog.get_course(course_id)

        if course is None:
            raise ValueError(
                f"Course {course_id} does not exist in catalog."
            )

        # Count only unique, supported semester offerings.
        offered_semesters = (
            set(course.offered_semesters) & set(SEMESTER_ORDER)
        )

        if not offered_semesters:
            return 0.0

        return 1.0 / len(offered_semesters)

    def _calculate_scheduling_priority(
        self,
        course_id: str,
        remaining_courses: set[str]
    ) -> tuple[int, float, int]:
        """Calculate a course's combined scheduling priority.

        Prioritizes courses lexicographically based on longest
        downstream prerequisite path, limited semester
        availability, and number of remaining dependents.

        Args:
            course_id: ID of the course being evaluated.
            remaining_courses: IDs of target courses that
                have not yet been scheduled.

        Returns:
            Tuple containing prerequisite chain length,
            availability priority, and dependency count.

        Raises:
            ValueError: If the course does not exist in the
                prerequisite graph or course catalog.
        """
        chain_length = self.graph.get_longest_dependent_path(
            course_id,
            remaining_courses
        )

        availability_priority = (
            self._calculate_availability_priority(course_id)
        )

        dependency_priority = (
            self._calculate_dependency_priority(
                course_id,
                remaining_courses
            )
        )

        # Tuple ordering establishes the priority hierarchy.
        return (
            chain_length,
            availability_priority,
            dependency_priority
        )

    def _sort_courses_by_priority(
        self,
        course_ids: set[str],
        remaining_courses: set[str]
    ) -> list[str]:
        """Sort courses by descending scheduling priority.

        Courses are ordered by prerequisite chain length,
        semester availability priority, and dependency count.
        Courses with identical priorities are ordered
        alphabetically by course ID.

        Args:
            course_ids: IDs of courses to be sorted.
            remaining_courses: IDs of target courses that
                have not yet been scheduled.

        Returns:
            List of course IDs ordered from highest to
            lowest scheduling priority.

        Raises:
            ValueError: If a course being sorted does not
                exist in the prerequisite graph or catalog.
        """
        def sorting_key(
            course_id: str
        ) -> tuple[int, float, int, str]:
            """Construct the sorting key for a course."""
            chain, availability, dependents = (
                self._calculate_scheduling_priority(
                    course_id,
                    remaining_courses
                )
            )

            # Negate numerical priorities to sort descending
            # while preserving alphabetical tie-breaking.
            return (
                -chain,
                -availability,
                -dependents,
                course_id
            )

        return sorted(course_ids, key=sorting_key)

    def _get_eligible_target_courses(
        self,
        remaining_courses: set[str],
        completed_courses: set[str],
        semester: str
    ) -> list[Course]:
        """Identify remaining target courses eligible for scheduling.

        A course is eligible if it has not been completed,
        is offered during the specified semester, and has
        all prerequisites satisfied.

        Args:
            remaining_courses: IDs of target courses that
                have not yet been scheduled.
            completed_courses: IDs of courses completed
                before the current semester.
            semester: Semester being scheduled.

        Returns:
            List of eligible target Course objects.
        """
        eligible_courses = self.catalog.get_eligible_courses(
            completed_courses,
            semester
        )

        # Exclude eligible courses that are not needed
        # for the selected academic pathway.
        return [
            course
            for course in eligible_courses
            if course.course_id in remaining_courses
        ]

    def _schedule_semester(
        self,
        student: Student,
        year: int,
        semester: str,
        remaining_courses: set[str],
        completed_courses: set[str]
    ) -> SemesterPlan:
        """Construct a semester using greedy course scheduling.

        Identifies eligible target courses, orders them by
        scheduling priority, and adds courses while respecting
        the student's maximum semester credit limit.

        Args:
            student: Student whose academic plan is being generated.
            year: Calendar year of the semester.
            semester: Semester being scheduled.
            remaining_courses: IDs of unscheduled target courses.
            completed_courses: IDs of courses completed before
                the current semester.

        Returns:
            A SemesterPlan containing the selected courses.

        Raises:
            ValueError: If semester information or credit limits
                are invalid.
        """
        semester_plan = SemesterPlan(
            year=year,
            semester=semester,
            min_credits=student.min_credits_per_semester,
            max_credits=student.max_credits_per_semester
        )

        eligible_courses = self._get_eligible_target_courses(
            remaining_courses,
            completed_courses,
            semester_plan.semester
        )

        # Index eligible courses for efficient lookup after sorting.
        eligible_by_id = {
            course.course_id: course
            for course in eligible_courses
        }

        ordered_course_ids = self._sort_courses_by_priority(
            set(eligible_by_id),
            remaining_courses
        )

        for course_id in ordered_course_ids:
            course = eligible_by_id[course_id]

            # Skip courses that cannot fit without preventing
            # smaller courses from being considered later.
            if semester_plan.can_add_course(course):
                semester_plan.add_course(course)

        return semester_plan

    def generate_plan(
        self,
        plan_id: str,
        student: Student,
        programs: list[DegreeProgram],
        start_year: int,
        start_semester: str
    ) -> PlanGenerationResult:
        """Generate and validate a multi-semester academic plan.

        Selects target courses required for the student's degree
        programs and schedules them chronologically while respecting
        prerequisites, semester availability, and maximum credit limits.

        Args:
            plan_id: Unique identifier for the generated plan.
            student: Student whose academic plan is being generated.
            programs: Degree programs included in the academic plan.
            start_year: Calendar year of the first planning semester.
            start_semester: First semester of the planning period.

        Returns:
            PlanGenerationResult containing the generated plan,
            validation results, and unscheduled target courses.

        Raises:
            ValueError: If planning dates, program requirements,
                or other planning inputs are invalid.
        """
        academic_plan = AcademicPlan(
            plan_id=plan_id,
            student_id=student.student_id
        )

        semester_dates = self._generate_semester_dates(
            start_year,
            start_semester,
            student.graduation_year,
            student.graduation_semester
        )

        remaining_courses = self._select_target_courses(
            student,
            programs
        )

        # Track projected completion without modifying
        # the student's actual academic record.
        completed_courses = student.completed_courses.copy()

        for year, semester in semester_dates:

            # Stop early if every target course is scheduled.
            if not remaining_courses:
                break

            semester_plan = self._schedule_semester(
                student,
                year,
                semester,
                remaining_courses,
                completed_courses
            )

            academic_plan.add_semester(semester_plan)

            scheduled_courses = {
                course.course_id
                for course in semester_plan.get_all_courses()
            }

            # Update projected completion only after the
            # entire semester has been scheduled.
            completed_courses.update(scheduled_courses)

            remaining_courses.difference_update(
                scheduled_courses
            )

        # Independently validate the generated academic plan.
        validation_result = self.validator.validate(
            academic_plan,
            student,
            programs
        )

        return PlanGenerationResult(
            plan=academic_plan,
            validation_result=validation_result,
            unscheduled_courses=remaining_courses
        )