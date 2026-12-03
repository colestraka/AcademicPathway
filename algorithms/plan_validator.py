"""Validates multi-semester academic plans against academic constraints."""

from models.academic_plan import AcademicPlan, SEMESTER_ORDER
from models.course_catalog import CourseCatalog
from models.degree_program import DegreeProgram
from models.semester_plan import SemesterPlan
from models.student import Student
from models.validation_result import (
    ValidationIssue,
    ValidationIssueType,
    ValidationResult
)

from copy import copy

class PlanValidator:
    """Evaluates academic plans against academic constraints.

    Validates course scheduling, prerequisites, credit limits,
    graduation deadlines, and degree requirements.

    Attributes:
        catalog: Course catalog used during validation.
    """

    def __init__(self, catalog: CourseCatalog) -> None:
        """Initialize an academic plan validator.

        Args:
            catalog: Course catalog used to validate academic plans.

        Raises:
            TypeError: If catalog is not a CourseCatalog object.
        """
        if not isinstance(catalog, CourseCatalog):
            raise TypeError("Catalog must be a CourseCatalog object.")

        self.catalog = catalog

    def _validate_student(
        self,
        plan: AcademicPlan,
        student: Student,
        result: ValidationResult
    ) -> None:
        """Validate that an academic plan belongs to the student.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            result: Validation result used to record issues.
        """
        if plan.student_id != student.student_id:
            issue = ValidationIssue(
                issue_type=ValidationIssueType.STUDENT_MISMATCH,
                message=(
                    f"Plan belongs to student {plan.student_id}, "
                    f"not student {student.student_id}."
                )
            )

            result.add_issue(issue)

    def _validate_graduation_deadline(
        self,
        plan: AcademicPlan,
        student: Student,
        result: ValidationResult
    ) -> None:
        """Validate that semesters do not exceed the graduation deadline.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            result: Validation result used to record issues.
        """
        graduation_key = (
            student.graduation_year,
            SEMESTER_ORDER[student.graduation_semester]
        )

        for semester_plan in plan.get_all_semesters():
            semester_key = (
                semester_plan.year,
                SEMESTER_ORDER[semester_plan.semester]
            )

            # The graduation semester itself is permitted.
            if semester_key > graduation_key:
                issue = ValidationIssue(
                    issue_type=ValidationIssueType.GRADUATION_DEADLINE,
                    message=(
                        f"{semester_plan.semester} "
                        f"{semester_plan.year} occurs after the "
                        f"graduation deadline of "
                        f"{student.graduation_semester} "
                        f"{student.graduation_year}."
                    ),
                    year=semester_plan.year,
                    semester=semester_plan.semester
                )

                result.add_issue(issue)

    def _validate_credit_loads(
        self,
        plan: AcademicPlan,
        result: ValidationResult
    ) -> None:
        """Validate the credit load of each scheduled semester.

        Args:
            plan: Academic plan being validated.
            result: Validation result used to record issues.
        """
        for semester_plan in plan.get_all_semesters():
            if not semester_plan.is_valid_credit_load():
                total_credits = semester_plan.get_total_credits()

                issue = ValidationIssue(
                    issue_type=ValidationIssueType.INVALID_CREDIT_LOAD,
                    message=(
                        f"{semester_plan.semester} "
                        f"{semester_plan.year} contains "
                        f"{total_credits} credits but requires "
                        f"between {semester_plan.min_credits} and "
                        f"{semester_plan.max_credits} credits."
                    ),
                    year=semester_plan.year,
                    semester=semester_plan.semester
                )

                result.add_issue(issue)

    def _validate_course_availability(
        self,
        plan: AcademicPlan,
        result: ValidationResult
    ) -> None:
        """Validate course existence and semester availability.

        Args:
            plan: Academic plan being validated.
            result: Validation result used to record issues.
        """
        for semester_plan in plan.get_all_semesters():
            for scheduled_course in semester_plan.get_all_courses():

                course = self.catalog.get_course(
                    scheduled_course.course_id
                )

                if course is None:
                    issue = ValidationIssue(
                        issue_type=ValidationIssueType.UNKNOWN_COURSE,
                        message=(
                            f"Course {scheduled_course.course_id} "
                            "does not exist in the course catalog."
                        ),
                        course_id=scheduled_course.course_id,
                        year=semester_plan.year,
                        semester=semester_plan.semester
                    )

                    result.add_issue(issue)

                    # Availability cannot be checked for an unknown course.
                    continue

                if not course.is_offered(semester_plan.semester):
                    issue = ValidationIssue(
                        issue_type=ValidationIssueType.COURSE_UNAVAILABLE,
                        message=(
                            f"Course {course.course_id} is not offered "
                            f"during {semester_plan.semester} "
                            f"{semester_plan.year}."
                        ),
                        course_id=course.course_id,
                        year=semester_plan.year,
                        semester=semester_plan.semester
                    )

                    result.add_issue(issue)

    def _validate_duplicate_courses(
        self,
        plan: AcademicPlan,
        student: Student,
        result: ValidationResult
    ) -> None:
        """Validate duplicate and previously completed courses.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            result: Validation result used to record issues.
        """
        seen_courses: set[str] = set()

        for semester_plan in plan.get_all_semesters():
            for course in semester_plan.get_all_courses():
                course_id = course.course_id

                if course_id in student.completed_courses:
                    issue = ValidationIssue(
                        issue_type=ValidationIssueType.ALREADY_COMPLETED,
                        message=(
                            f"Course {course_id} has already "
                            "been completed."
                        ),
                        course_id=course_id,
                        year=semester_plan.year,
                        semester=semester_plan.semester
                    )

                    result.add_issue(issue)

                if course_id in seen_courses:
                    issue = ValidationIssue(
                        issue_type=ValidationIssueType.DUPLICATE_COURSE,
                        message=(
                            f"Course {course_id} has already "
                            "been scheduled in the academic plan."
                        ),
                        course_id=course_id,
                        year=semester_plan.year,
                        semester=semester_plan.semester
                    )

                    result.add_issue(issue)

                # Track every encountered course for future comparisons.
                seen_courses.add(course_id)

    def _validate_prerequisites(
        self,
        plan: AcademicPlan,
        student: Student,
        result: ValidationResult
    ) -> None:
        """Validate prerequisites for all scheduled courses.

        Prerequisites must be completed before the semester
        in which a course is scheduled.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            result: Validation result used to record issues.
        """
        completed_courses = student.completed_courses.copy()

        for semester_plan in plan.get_all_semesters():
            semester_courses: set[str] = set()

            for scheduled_course in semester_plan.get_all_courses():
                course = self.catalog.get_course(
                    scheduled_course.course_id
                )

                # Unknown courses are handled by availability validation.
                if course is None:
                    continue

                missing_prerequisites = (
                    set(course.prerequisites) - completed_courses
                )

                if missing_prerequisites:
                    issue = ValidationIssue(
                        issue_type=ValidationIssueType.MISSING_PREREQUISITE,
                        message=(
                            f"Course {course.course_id} is missing "
                            f"prerequisites: "
                            f"{', '.join(sorted(missing_prerequisites))}."
                        ),
                        course_id=course.course_id,
                        year=semester_plan.year,
                        semester=semester_plan.semester
                    )

                    result.add_issue(issue)

                semester_courses.add(course.course_id)

            # Update only after checking the entire semester.
            completed_courses.update(semester_courses)

    def _validate_degree_requirements(
        self,
        plan: AcademicPlan,
        student: Student,
        programs: list[DegreeProgram],
        result: ValidationResult
    ) -> None:
        """Validate projected completion of degree requirements.

        Evaluates degree requirements using previously completed
        courses and known courses scheduled in the academic plan.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            programs: Degree programs to evaluate.
            result: Validation result used to record issues.
        """
        projected_student = copy(student)

        planned_courses = {
            course_id
            for course_id in plan.get_all_course_ids()
            if self.catalog.contains_course(course_id)
        }

        # Create an independent set without modifying the original student.
        projected_student.completed_courses = (
            student.completed_courses | planned_courses
        )

        for program in programs:
            unsatisfied_requirements = (
                program.get_unsatisfied_requirements(
                    projected_student,
                    self.catalog
                )
            )

            for requirement in unsatisfied_requirements:
                issue = ValidationIssue(
                    issue_type=(
                        ValidationIssueType.UNSATISFIED_REQUIREMENT
                    ),
                    message=(
                        f"Requirement '{requirement.name}' "
                        f"for program '{program.name}' "
                        "has not been satisfied."
                    ),
                    requirement_id=requirement.requirement_id,
                    program_id=program.program_id
                )

                result.add_issue(issue)

    def validate(
        self,
        plan: AcademicPlan,
        student: Student,
        programs: list[DegreeProgram]
    ) -> ValidationResult:
        """Validate an academic plan against academic constraints.

        Args:
            plan: Academic plan being validated.
            student: Student associated with the academic plan.
            programs: Degree programs to evaluate.

        Returns:
            ValidationResult containing all detected validation issues.
        """
        result = ValidationResult()

        self._validate_student(plan, student, result)
        self._validate_graduation_deadline(plan, student, result)
        self._validate_credit_loads(plan, result)
        self._validate_course_availability(plan, result)
        self._validate_duplicate_courses(plan, student, result)
        self._validate_prerequisites(plan, student, result)
        self._validate_degree_requirements(
            plan, student, programs, result
        )

        return result



