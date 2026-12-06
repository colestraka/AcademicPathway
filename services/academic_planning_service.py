"""Coordinate academic planning operations and persistent storage."""

from algorithms.plan_generator import PlanGenerator
from algorithms.plan_optimizer import PlanOptimizer
from algorithms.plan_validator import PlanValidator

from database.connection import DatabaseManager

from models.academic_plan import AcademicPlan
from models.course_catalog import CourseCatalog
from models.degree_program import DegreeProgram
from models.student import Student
from models.optimization_preferences import OptimizationPreferences
from models.optimization_result import OptimizationResult
from models.plan_generation_result import PlanGenerationResult
from models.validation_result import ValidationResult

from repositories.course_repository import CourseRepository
from repositories.student_repository import StudentRepository
from repositories.degree_program_repository import (
    DegreeProgramRepository
)
from repositories.academic_plan_repository import (
    AcademicPlanRepository
)


class AcademicPlanningService:
    """Coordinate academic planning algorithms and repositories."""

    def __init__(self, database: DatabaseManager) -> None:
        """Initialize the academic planning service.

        Args:
            database: Manager responsible for database connections.

        Raises:
            TypeError: If database is not a DatabaseManager.
        """
        if not isinstance(database, DatabaseManager):
            raise TypeError(
                "Database must be a DatabaseManager object."
            )

        self.database = database

        self.course_repository = CourseRepository(database)
        self.student_repository = StudentRepository(database)
        self.program_repository = DegreeProgramRepository(database)
        self.plan_repository = AcademicPlanRepository(database)

    def load_catalog(self) -> CourseCatalog:
        """Reconstruct the course catalog from persistent storage.

        Returns:
            Course catalog containing all stored courses.
        """
        catalog = CourseCatalog()

        for course in self.course_repository.get_all_courses():
            catalog.add_course(course)

        return catalog

    def _get_student(self, student_id: str) -> Student:
        """Retrieve a student required for a planning operation.

        Args:
            student_id: Unique identifier of the student.

        Returns:
            Requested student.

        Raises:
            ValueError: If the student does not exist.
        """
        student = self.student_repository.get_student(student_id)

        if student is None:
            raise ValueError(
                f"Student not found: {student_id}"
            )

        return student

    def _get_programs(
        self,
        program_ids: list[str]
    ) -> list[DegreeProgram]:
        """Retrieve degree programs required for academic planning.

        Args:
            program_ids: Identifiers of the requested degree programs.

        Returns:
            Requested degree programs.

        Raises:
            ValueError: If no programs are provided, identifiers
                are duplicated, or a program does not exist.
        """
        if not program_ids:
            raise ValueError(
                "At least one degree program is required."
            )

        if len(program_ids) != len(set(program_ids)):
            raise ValueError(
                "Duplicate degree program identifiers."
            )

        programs: list[DegreeProgram] = []

        for program_id in program_ids:
            program = self.program_repository.get_program(
                program_id
            )

            if program is None:
                raise ValueError(
                    f"Degree program not found: {program_id}"
                )

            programs.append(program)

        return programs

    def generate_plan(
        self,
        plan_id: str,
        student_id: str,
        program_ids: list[str],
        start_year: int,
        start_semester: str,
        save: bool = False
    ) -> PlanGenerationResult:
        """Generate an academic plan using persisted information.

        Args:
            plan_id: Identifier for the generated plan.
            student_id: Identifier of the student.
            program_ids: Degree programs to satisfy.
            start_year: First academic planning year.
            start_semester: First academic planning semester.
            save: Whether to persist a successful plan.

        Returns:
            Result of the greedy planning algorithm.
        """
        student = self._get_student(student_id)
        programs = self._get_programs(program_ids)
        catalog = self.load_catalog()

        generator = PlanGenerator(catalog)

        result = generator.generate_plan(
            plan_id=plan_id,
            student=student,
            programs=programs,
            start_year=start_year,
            start_semester=start_semester
        )

        # Avoid automatically persisting incomplete or invalid plans.
        if save and result.is_successful:
            self.plan_repository.add_plan(result.plan)

        return result

    def optimize_plan(
        self,
        plan_id: str,
        student_id: str,
        program_ids: list[str],
        start_year: int,
        start_semester: str,
        preferences: OptimizationPreferences | None = None,
        max_states: int | None = 100_000,
        save: bool = False
    ) -> OptimizationResult:
        """Optimize an academic plan using persisted information.

        Args:
            plan_id: Identifier for the optimized plan.
            student_id: Identifier of the student.
            program_ids: Degree programs to satisfy.
            start_year: First academic planning year.
            start_semester: First academic planning semester.
            preferences: Optional optimization priorities.
            max_states: Maximum number of search states to explore.
            save: Whether to persist a successful plan.

        Returns:
            Result of the academic plan optimization.
        """
        student = self._get_student(student_id)
        programs = self._get_programs(program_ids)
        catalog = self.load_catalog()

        optimizer = PlanOptimizer(catalog)

        result = optimizer.optimize_plan(
            plan_id=plan_id,
            student=student,
            programs=programs,
            start_year=start_year,
            start_semester=start_semester,
            preferences=preferences,
            max_states=max_states
        )

        if save and result.is_successful and result.plan is not None:
            self.plan_repository.add_plan(result.plan)

        return result

    def validate_plan(
        self,
        plan_id: str,
        program_ids: list[str]
    ) -> ValidationResult:
        """Validate a saved academic plan.

        Args:
            plan_id: Identifier of the saved academic plan.
            program_ids: Degree programs the plan must satisfy.

        Returns:
            Academic plan validation result.

        Raises:
            ValueError: If the plan, student, or a requested
                degree program does not exist.
        """
        plan = self.plan_repository.get_plan(plan_id)

        if plan is None:
            raise ValueError(
                f"Academic plan not found: {plan_id}"
            )

        student = self._get_student(plan.student_id)
        programs = self._get_programs(program_ids)
        catalog = self.load_catalog()

        validator = PlanValidator(catalog)

        return validator.validate(
            plan,
            student,
            programs
        )