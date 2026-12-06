"""Academic plan optimization using constraint-based search."""

from algorithms.plan_generator import PlanGenerator
from algorithms.plan_scorer import PlanScorer
from algorithms.plan_validator import PlanValidator
from algorithms.prerequisite_graph import PrerequisiteGraph
from models.course_catalog import CourseCatalog

from math import isfinite

from models.course import Course

from models.search_state import SearchState
from models.student import Student

from models.academic_plan import AcademicPlan, SEMESTER_ORDER

from copy import copy

from models.degree_program import DegreeProgram
from models.semester_plan import SemesterPlan

from models.optimization_preferences import OptimizationPreferences
from models.optimization_result import OptimizationResult
from models.plan_score import PlanScore
from models.validation_result import ValidationResult

class PlanOptimizer:
    """Search for academic plans that satisfy student preferences.

    The optimizer explores alternative course selections and
    semester schedules to improve upon greedy academic planning.

    Attributes:
        catalog: Catalog containing available courses.
        graph: Graph representing prerequisite relationships.
        validator: Validator used to check academic plans.
        scorer: Scorer used to evaluate optimization objectives.
        generator: Greedy generator used to establish a baseline.
    """

    def __init__(self, catalog: CourseCatalog) -> None:
        """Initialize the academic plan optimizer.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            TypeError: If catalog is not a CourseCatalog object.
            ValueError: If prerequisite relationships are invalid
                or contain a cycle.
        """
        if not isinstance(catalog, CourseCatalog):
            raise TypeError(
                "Catalog must be a CourseCatalog object."
            )

        self.catalog = catalog
        self.graph = PrerequisiteGraph(catalog)

        # Cyclic prerequisites cannot be satisfied through
        # ordinary chronological course scheduling.
        if self.graph.has_cycle():
            raise ValueError(
                "Prerequisite graph contains a cycle."
            )

        self.validator = PlanValidator(catalog)
        self.scorer = PlanScorer()
        self.generator = PlanGenerator(catalog)

    @staticmethod
    def _generate_semester_combinations(
        eligible_courses: list[Course],
        min_credits: float,
        max_credits: float
    ) -> list[frozenset[str]]:
        """Generate valid semester course combinations.

        Uses recursive backtracking to explore course subsets.
        Credit-based pruning eliminates branches that cannot
        satisfy the semester credit requirements.

        Args:
            eligible_courses: Courses eligible for scheduling.
            min_credits: Minimum allowed semester credits.
            max_credits: Maximum allowed semester credits.

        Returns:
            A list of valid course ID combinations.

        Raises:
            TypeError: If an eligible course is not a Course.
            ValueError: If credit limits, course credits,
                or duplicate course IDs are invalid.
        """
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

        seen_courses: set[str] = set()

        for course in eligible_courses:
            if not isinstance(course, Course):
                raise TypeError(
                    "Eligible courses must be Course objects."
                )

            if not isfinite(course.credits) or course.credits < 0:
                raise ValueError(
                    f"Course {course.course_id} has invalid credits."
                )

            if course.course_id in seen_courses:
                raise ValueError(
                    f"Duplicate course ID: {course.course_id}."
                )

            seen_courses.add(course.course_id)

        # Sort courses to ensure deterministic search ordering.
        courses = sorted(
            eligible_courses,
            key=lambda course: course.course_id
        )

        course_count = len(courses)

        combinations: list[frozenset[str]] = []

        # Precompute remaining credits for minimum-credit pruning.
        suffix_credits = [0.0] * (course_count + 1)

        for index in range(course_count - 1, -1, -1):
            suffix_credits[index] = (
                courses[index].credits
                + suffix_credits[index + 1]
            )

        def backtrack(
            index: int,
            selected_courses: set[str],
            total_credits: float
        ) -> None:
            """Explore valid course selections recursively."""
            # Prune combinations exceeding the maximum.
            if total_credits > max_credits:
                return

            # Prune combinations unable to reach the minimum.
            if (
                total_credits + suffix_credits[index]
                < min_credits
            ):
                return

            # All courses have been considered.
            if index == course_count:
                if min_credits <= total_credits <= max_credits:
                    combinations.append(
                        frozenset(selected_courses)
                    )

                return

            course = courses[index]

            # Include the current course.
            selected_courses.add(course.course_id)

            backtrack(
                index + 1,
                selected_courses,
                total_credits + course.credits
            )

            # Undo the inclusion before exploring exclusion.
            selected_courses.remove(course.course_id)

            backtrack(
                index + 1,
                selected_courses,
                total_credits
            )

        backtrack(0, set(), 0.0)

        return combinations

    @staticmethod
    def _create_initial_state(student: Student) -> SearchState:
        """Create the initial state for academic plan optimization.

        Previously completed courses are included in the completed
        course collection but not in the scheduling history.

        Args:
            student: Student whose academic plan is being optimized.

        Returns:
            The initial search state.

        Raises:
            TypeError: If student is not a Student object.
        """
        if not isinstance(student, Student):
            raise TypeError(
                "Student must be a Student object."
            )

        return SearchState(
            semester_index=0,
            completed_courses=frozenset(
                student.completed_courses
            )
        )

    def _get_eligible_courses(
        self,
        state: SearchState,
        semester: str
    ) -> list[Course]:
        """Retrieve courses eligible for the current search state.

        Courses must be offered during the specified semester,
        must not have been completed, and must have all
        prerequisites satisfied.

        Args:
            state: Current academic planning search state.
            semester: Semester for which courses are being selected.

        Returns:
            A list of eligible Course objects.

        Raises:
            TypeError: If state is not a SearchState object.
            ValueError: If the semester is invalid.
        """
        if not isinstance(state, SearchState):
            raise TypeError(
                "State must be a SearchState object."
            )

        semester = semester.strip().capitalize()

        if semester not in SEMESTER_ORDER:
            raise ValueError(
                "Semester must be Fall or Spring."
            )

        # Reuse catalog eligibility logic instead of duplicating
        # prerequisite and availability checks.
        return self.catalog.get_eligible_courses(
            set(state.completed_courses),
            semester
        )

    def _are_requirements_satisfied(
        self,
        state: SearchState,
        student: Student,
        programs: list[DegreeProgram]
    ) -> bool:
        """Determine whether a search state satisfies all programs.

        Evaluates projected academic progress without modifying
        the student's actual completed courses.

        Args:
            state: Current academic planning search state.
            student: Original student being evaluated.
            programs: Degree programs that must be satisfied.

        Returns:
            True if every degree program is satisfied.
        """
        projected_student = copy(student)

        # Replace actual academic progress with projected progress.
        projected_student.completed_courses = set(
            state.completed_courses
        )

        return all(
            program.is_satisfied(
                projected_student,
                self.catalog
            )
            for program in programs
        )

    def _build_academic_plan(
        self,
        plan_id: str,
        student: Student,
        state: SearchState,
        semester_dates: list[tuple[int, str]]
    ) -> AcademicPlan:
        """Convert a search state into an academic plan.

        Reconstructs semester plans using the chronological
        scheduling history and canonical catalog courses.

        Args:
            plan_id: Unique identifier for the academic plan.
            student: Student associated with the plan.
            state: Search state containing scheduling decisions.
            semester_dates: Chronological planning timeline.

        Returns:
            An AcademicPlan representing the search state.

        Raises:
            ValueError: If scheduling history exceeds the
                planning timeline or references unknown courses.
        """
        if state.semester_index > len(semester_dates):
            raise ValueError(
                "Scheduling history exceeds the planning timeline."
            )

        academic_plan = AcademicPlan(
            plan_id=plan_id,
            student_id=student.student_id
        )

        for index, course_ids in enumerate(
            state.scheduled_semesters
        ):
            year, semester = semester_dates[index]

            semester_plan = SemesterPlan(
                year=year,
                semester=semester,
                min_credits=student.min_credits_per_semester,
                max_credits=student.max_credits_per_semester
            )

            # Sort IDs to ensure deterministic plan construction.
            for course_id in sorted(course_ids):
                course = self.catalog.get_course(course_id)

                if course is None:
                    raise ValueError(
                        f"Course {course_id} does not exist "
                        "in catalog."
                    )

                semester_plan.add_course(course)

            academic_plan.add_semester(semester_plan)

        return academic_plan

    def _search(
        self,
        plan_id: str,
        student: Student,
        programs: list[DegreeProgram],
        semester_dates: list[tuple[int, str]],
        preferences: OptimizationPreferences,
        max_states: int | None = None
    ) -> OptimizationResult:
        """Explore academic pathways using recursive depth-first search.

        Generates valid semester combinations and recursively explores
        alternative academic pathways. Completed plans are validated
        and scored, retaining the best valid solution discovered.

        Args:
            plan_id: Unique identifier for the academic plan.
            student: Student whose academic plan is being optimized.
            programs: Degree programs that must be satisfied.
            semester_dates: Chronological planning timeline.
            preferences: Weights assigned to optimization objectives.
            max_states: Optional maximum number of states to explore.

        Returns:
            An OptimizationResult containing the best valid plan
            and search statistics.

        Raises:
            ValueError: If the planning timeline or state limit
                is invalid.
        """
        if not semester_dates:
            raise ValueError(
                "Planning timeline cannot be empty."
            )

        if max_states is not None:
            if type(max_states) is not int or max_states <= 0:
                raise ValueError(
                    "Maximum states must be a positive integer."
                )

        start_year, start_semester = semester_dates[0]

        best_plan: AcademicPlan | None = None
        best_score: PlanScore | None = None
        best_validation: ValidationResult | None = None

        states_explored = 0
        valid_plans_found = 0
        search_completed = True

        initial_state = self._create_initial_state(student)

        # Cache feasibility results for equivalent academic progress.
        feasibility_cache: dict[
            tuple[int, frozenset[str]], bool
        ] = {}

        cache_hits = 0
        cache_misses = 0

        def is_feasible(state: SearchState) -> bool:
            """Determine feasibility using cached search results.

            Args:
                state: Current academic planning search state.

            Returns:
                True if the state passes all feasibility checks,
                otherwise False.
            """
            nonlocal cache_hits, cache_misses

            cache_key = (
                state.semester_index,
                state.completed_courses
            )

            if cache_key in feasibility_cache:
                cache_hits += 1
                return feasibility_cache[cache_key]

            cache_misses += 1

            feasibility_cache[cache_key] = (
                    self._has_sufficient_credit_capacity(
                        state,
                        student,
                        programs,
                        semester_dates
                    )
                    and self._can_satisfy_remaining_requirements(
                state,
                student,
                programs,
                semester_dates
            )
            )

            return feasibility_cache[cache_key]

        def backtrack(state: SearchState) -> None:
            """Recursively explore alternative academic pathways."""
            nonlocal best_plan
            nonlocal best_score
            nonlocal best_validation
            nonlocal states_explored
            nonlocal valid_plans_found
            nonlocal search_completed

            # Stop if the configured search budget is exhausted.
            if (
                max_states is not None
                and states_explored >= max_states
            ):
                search_completed = False
                return

            states_explored += 1

            # Evaluate a potential solution before checking the
            # deadline so final-semester graduation is permitted.
            if self._are_requirements_satisfied(
                state,
                student,
                programs
            ):
                plan = self._build_academic_plan(
                    plan_id,
                    student,
                    state,
                    semester_dates
                )

                validation = self.validator.validate(
                    plan,
                    student,
                    programs
                )

                if validation.is_valid:
                    valid_plans_found += 1

                    score = self.scorer.score_plan(
                        plan,
                        student,
                        self.catalog,
                        start_year,
                        start_semester
                    )

                    # Retain the lowest weighted score discovered.
                    if (
                        best_score is None
                        or score.calculate_weighted_score(preferences)
                        < best_score.calculate_weighted_score(
                            preferences
                        )
                    ):
                        best_plan = plan
                        best_score = score
                        best_validation = validation

                # Graduation terminates this academic pathway.
                return

            if state.semester_index >= len(semester_dates):
                return

            # Reuse feasibility results for equivalent academic progress.
            if not is_feasible(state):
                return

            # Eliminate branches that cannot improve the best known plan.
            if best_score is not None:
                lower_bound = self._calculate_score_lower_bound(
                    state,
                    student,
                    programs,
                    semester_dates,
                    preferences
                )

                incumbent_score = best_score.calculate_weighted_score(
                    preferences
                )

                # Allow a small tolerance for floating-point rounding.
                if lower_bound > incumbent_score + 1e-9:
                    return

            _, semester = semester_dates[state.semester_index]

            eligible_courses = self._get_eligible_courses(
                state,
                semester
            )

            combinations = self._generate_semester_combinations(
                eligible_courses,
                student.min_credits_per_semester,
                student.max_credits_per_semester
            )

            # Explore each possible semester independently.
            for combination in combinations:
                next_state = state.advance(combination)

                backtrack(next_state)

                # Propagate search interruption to earlier calls.
                if not search_completed:
                    return

        backtrack(initial_state)

        return OptimizationResult(
            plan=best_plan,
            score=best_score,
            validation_result=best_validation,
            states_explored=states_explored,
            valid_plans_found=valid_plans_found,
            search_completed=search_completed,
            cache_hits=cache_hits,
            cache_misses=cache_misses
        )

    def _validate_optimization_inputs(
        self,
        plan_id: str,
        student: Student,
        programs: list[DegreeProgram],
        preferences: OptimizationPreferences,
        max_states: int | None
    ) -> None:
        """Validate inputs before beginning academic optimization.

        Invalid inputs are rejected before recursive search begins
        to avoid unnecessary computation.

        Args:
            plan_id: Unique identifier for the academic plan.
            student: Student whose plan is being optimized.
            programs: Degree programs that must be satisfied.
            preferences: Optimization objective weights.
            max_states: Optional maximum number of search states.

        Raises:
            TypeError: If an input has an unsupported type.
            ValueError: If an input contains invalid data.
        """
        if not isinstance(plan_id, str):
            raise TypeError("Plan ID must be a string.")

        if not plan_id.strip():
            raise ValueError("Plan ID cannot be empty.")

        if not isinstance(student, Student):
            raise TypeError(
                "Student must be a Student object."
            )

        if not isinstance(programs, list):
            raise TypeError("Programs must be a list.")

        if not programs:
            raise ValueError(
                "At least one degree program is required."
            )

        if not isinstance(
            preferences,
            OptimizationPreferences
        ):
            raise TypeError(
                "Preferences must be an OptimizationPreferences object."
            )

        if max_states is not None:
            if type(max_states) is not int or max_states <= 0:
                raise ValueError(
                    "Maximum states must be a positive integer."
                )

        minimum = student.min_credits_per_semester
        maximum = student.max_credits_per_semester

        if not isfinite(minimum) or minimum < 0:
            raise ValueError(
                "Minimum credits must be finite and nonnegative."
            )

        if not isfinite(maximum) or maximum <= 0:
            raise ValueError(
                "Maximum credits must be finite and positive."
            )

        if minimum > maximum:
            raise ValueError(
                "Minimum credits cannot exceed maximum credits."
            )

        # Completed courses must reference canonical catalog entries.
        for course_id in student.completed_courses:
            if not self.catalog.contains_course(course_id):
                raise ValueError(
                    f"Completed course {course_id} "
                    "does not exist in catalog."
                )

        # Reject invalid credit values before exploring combinations.
        for course in self.catalog.get_all_courses():
            if not isfinite(course.credits) or course.credits < 0:
                raise ValueError(
                    f"Course {course.course_id} has invalid credits."
                )

        # Ensure every program contains valid degree requirements.
        for program in programs:
            if not isinstance(program, DegreeProgram):
                raise TypeError(
                    "Programs must contain DegreeProgram objects."
                )

            program.validate(self.catalog)

    def optimize_plan(
        self,
        plan_id: str,
        student: Student,
        programs: list[DegreeProgram],
        start_year: int,
        start_semester: str,
        preferences: OptimizationPreferences | None = None,
        max_states: int | None = 100_000
    ) -> OptimizationResult:
        """Find an optimized academic plan for a student.

        Explores alternative academic pathways while respecting
        prerequisites, course availability, credit limits, degree
        requirements, and the student's graduation deadline.

        Args:
            plan_id: Unique identifier for the academic plan.
            student: Student whose academic plan is being optimized.
            programs: Degree programs that must be satisfied.
            start_year: First year of the planning period.
            start_semester: First semester of the planning period.
            preferences: Optional optimization objective weights.
                Default preferences are used when omitted.
            max_states: Maximum number of search states to explore.
                Pass None to perform an unrestricted search.

        Returns:
            An OptimizationResult containing the best valid plan
            discovered and associated search statistics.

        Raises:
            TypeError: If an input has an unsupported type.
            ValueError: If optimization inputs or planning dates
                are invalid.
        """
        if preferences is None:
            preferences = OptimizationPreferences()

        self._validate_optimization_inputs(
            plan_id,
            student,
            programs,
            preferences,
            max_states
        )

        if type(start_year) is not int:
            raise TypeError("Starting year must be an integer.")

        if not isinstance(start_semester, str):
            raise TypeError("Starting semester must be a string.")

        if type(student.graduation_year) is not int:
            raise TypeError("Graduation year must be an integer.")

        if not isinstance(student.graduation_semester, str):
            raise TypeError("Graduation semester must be a string.")

        semester_dates = self.generator._generate_semester_dates(
            start_year,
            start_semester,
            student.graduation_year,
            student.graduation_semester
        )

        return self._search(
            plan_id=plan_id,
            student=student,
            programs=programs,
            semester_dates=semester_dates,
            preferences=preferences,
            max_states=max_states
        )

    def _get_outstanding_required_courses(
            self,
            mandatory_courses: set[str],
            completed_courses: frozenset[str]
    ) -> set[str]:
        """Identify mandatory courses and outstanding prerequisites.

        Traverse prerequisite relationships using depth-first
        search, stopping at courses that have already been
        completed.

        Args:
            mandatory_courses: Course IDs explicitly required
                by degree programs.
            completed_courses: Course IDs completed in the
                current search state.

        Returns:
            A set containing outstanding mandatory courses
            and their necessary prerequisites.
        """
        outstanding_courses: set[str] = set()

        def dfs(course_id: str) -> None:
            """Recursively identify outstanding prerequisites."""

            # Completed courses require no additional coursework.
            if course_id in completed_courses:
                return

            # Avoid revisiting shared prerequisites.
            if course_id in outstanding_courses:
                return

            outstanding_courses.add(course_id)

            for prerequisite in self.graph.get_direct_prerequisites(
                    course_id
            ):
                dfs(prerequisite)

        for course_id in mandatory_courses:
            dfs(course_id)

        return outstanding_courses

    def _has_sufficient_credit_capacity(
            self,
            state: SearchState,
            student: Student,
            programs: list[DegreeProgram],
            semester_dates: list[tuple[int, str]]
    ) -> bool:
        """Determine whether remaining credit capacity is sufficient.

        Calculate a conservative lower bound on required credits
        using outstanding mandatory courses and their prerequisites.

        Args:
            state: Current academic planning search state.
            student: Student whose academic plan is being optimized.
            programs: Degree programs the student must satisfy.
            semester_dates: Complete planning timeline.

        Returns:
            True if remaining credit capacity is sufficient for
            mandatory coursework, otherwise False.
        """
        remaining_semesters = (
                len(semester_dates) - state.semester_index
        )

        remaining_credit_capacity = (
                remaining_semesters * student.max_credits_per_semester
        )

        # Evaluate requirements using the current search branch.
        projected_student = copy(student)
        projected_student.completed_courses = set(
            state.completed_courses
        )

        mandatory_courses = self.generator._get_mandatory_courses(
            projected_student,
            programs
        )

        outstanding_courses = self._get_outstanding_required_courses(
            mandatory_courses,
            state.completed_courses
        )

        required_credits = self.generator._calculate_total_credits(
            outstanding_courses
        )

        # Allow a small tolerance for floating-point rounding.
        return required_credits <= remaining_credit_capacity + 1e-9

    def _has_sufficient_course_availability(
        self,
        state: SearchState,
        student: Student,
        programs: list[DegreeProgram],
        semester_dates: list[tuple[int, str]]
    ) -> bool:
        """Determine whether outstanding required courses are offered.

        Check whether every mandatory course and outstanding
        prerequisite is offered during at least one remaining
        semester.

        Args:
            state: Current academic planning search state.
            student: Student whose plan is being optimized.
            programs: Degree programs the student must satisfy.
            semester_dates: Complete planning timeline.

        Returns:
            True if every outstanding required course is offered
            during at least one remaining semester, otherwise False.
        """
        remaining_semesters = {
            semester
            for _, semester in semester_dates[state.semester_index:]
        }

        projected_student = copy(student)
        projected_student.completed_courses = set(
            state.completed_courses
        )

        mandatory_courses = self.generator._get_mandatory_courses(
            projected_student,
            programs
        )

        outstanding_courses = self._get_outstanding_required_courses(
            mandatory_courses,
            state.completed_courses
        )

        for course_id in outstanding_courses:
            course = self.catalog.get_course(course_id)

            if course is None:
                raise ValueError(
                    f"Course {course_id} does not exist in catalog."
                )

            # At least one remaining semester must offer the course.
            if not any(
                course.is_offered(semester)
                for semester in remaining_semesters
            ):
                return False

        return True

    def _get_reachable_courses(
        self,
        state: SearchState,
        semester_dates: list[tuple[int, str]]
    ) -> set[str]:
        """Identify courses reachable before the graduation deadline.

        Simulate course completion across remaining semesters
        while ignoring semester credit limits. This provides
        an optimistic estimate of achievable coursework.

        Args:
            state: Current academic planning search state.
            semester_dates: Complete planning timeline.

        Returns:
            A set containing previously completed courses
            and all potentially reachable future courses.
        """
        reachable_courses = set(state.completed_courses)

        for _, semester in semester_dates[state.semester_index:]:
            eligible_courses = self.catalog.get_eligible_courses(
                reachable_courses,
                semester
            )

            # Update only after determining all eligible courses
            # to prevent same-semester prerequisite completion.
            reachable_courses.update(
                course.course_id
                for course in eligible_courses
            )

        return reachable_courses

    def _can_satisfy_remaining_requirements(
        self,
        state: SearchState,
        student: Student,
        programs: list[DegreeProgram],
        semester_dates: list[tuple[int, str]]
    ) -> bool:
        """Determine whether remaining degree requirements are reachable.

        Evaluate degree requirements using an optimistic projection
        of all courses that could be completed before graduation.

        Args:
            state: Current academic planning search state.
            student: Student whose plan is being optimized.
            programs: Degree programs the student must satisfy.
            semester_dates: Complete planning timeline.

        Returns:
            True if all degree requirements could potentially
            be satisfied, otherwise False.
        """
        reachable_courses = self._get_reachable_courses(
            state,
            semester_dates
        )

        # Evaluate optimistic completion without modifying the student.
        projected_student = copy(student)
        projected_student.completed_courses = reachable_courses

        return all(
            program.is_satisfied(
                projected_student,
                self.catalog
            )
            for program in programs
        )

    def _calculate_heavy_workload_lower_bound(
        self,
        state: SearchState,
        student: Student,
        total_semesters: int
    ) -> float:
        """Calculate a lower bound on the heavy workload penalty.

        Existing semester workloads cannot be removed from a
        continuation of the current search state.

        Args:
            state: Current academic planning search state.
            student: Student whose plan is being optimized.
            total_semesters: Maximum available planning semesters.

        Returns:
            Minimum possible heavy workload penalty.
        """
        if total_semesters <= 0:
            return 0.0

        total_squared_utilization = 0.0

        for course_ids in state.scheduled_semesters:
            semester_credits = (
                self.generator._calculate_total_credits(course_ids)
            )

            utilization = min(
                1.0,
                semester_credits / student.max_credits_per_semester
            )

            total_squared_utilization += utilization ** 2

        # Use the maximum possible number of semesters to
        # avoid overestimating the final workload penalty.
        return total_squared_utilization / total_semesters

    def _calculate_score_lower_bound(
        self,
        state: SearchState,
        student: Student,
        programs: list[DegreeProgram],
        semester_dates: list[tuple[int, str]],
        preferences: OptimizationPreferences
    ) -> float:
        """Calculate an optimistic lower bound on a branch's score.

        Estimate the minimum possible optimization penalties
        using scheduled coursework and outstanding mandatory
        requirements.

        Args:
            state: Current academic planning search state.
            student: Student whose plan is being optimized.
            programs: Degree programs the student must satisfy.
            semester_dates: Complete planning timeline.
            preferences: Optimization objective weights.

        Returns:
            A conservative lower bound on the weighted score
            of any valid continuation of the current state.
        """
        projected_student = copy(student)
        projected_student.completed_courses = set(
            state.completed_courses
        )

        mandatory_courses = self.generator._get_mandatory_courses(
            projected_student,
            programs
        )

        outstanding_courses = self._get_outstanding_required_courses(
            mandatory_courses,
            state.completed_courses
        )

        # Identify courses scheduled during the current search.
        scheduled_courses = (
            set(state.completed_courses)
            - student.completed_courses
        )

        # Every valid continuation must include these courses.
        minimum_courses = scheduled_courses | outstanding_courses

        remaining_catalog_courses = {
            course.course_id
            for course in self.catalog.get_all_courses()
        } - student.completed_courses

        minimum_credits = self.generator._calculate_total_credits(
            minimum_courses
        )

        available_credits = self.generator._calculate_total_credits(
            remaining_catalog_courses
        )

        course_penalty = (
            len(minimum_courses) / len(remaining_catalog_courses)
            if remaining_catalog_courses
            else 0.0
        )

        credit_penalty = (
            min(1.0, minimum_credits / available_credits)
            if available_credits > 0
            else 0.0
        )

        early_graduation_penalty = min(
            1.0,
            state.semester_index / len(semester_dates)
        )

        heavy_workload_penalty = (
            self._calculate_heavy_workload_lower_bound(
                state,
                student,
                len(semester_dates)
            )
        )

        lower_bound = PlanScore(
            early_graduation_penalty=early_graduation_penalty,
            workload_balance_penalty=0.0,
            unnecessary_courses_penalty=course_penalty,
            unnecessary_credits_penalty=credit_penalty,
            heavy_workload_penalty=heavy_workload_penalty,
            graduation_date_penalty=0.0
        )

        return lower_bound.calculate_weighted_score(preferences)