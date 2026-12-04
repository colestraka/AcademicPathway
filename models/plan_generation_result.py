"""Represents the outcome of academic plan generation."""

from models.academic_plan import AcademicPlan
from models.validation_result import ValidationResult


class PlanGenerationResult:
    """Stores a generated academic plan and its generation outcome."""

    def __init__(
        self,
        plan: AcademicPlan,
        validation_result: ValidationResult,
        unscheduled_courses: set[str]
    ) -> None:
        """Initialize an academic plan generation result.

        Args:
            plan: Generated academic plan.
            validation_result: Validation results for the plan.
            unscheduled_courses: Target course IDs that could
                not be scheduled.
        """
        self.plan = plan
        self.validation_result = validation_result
        self.unscheduled_courses = unscheduled_courses.copy()

    @property
    def is_complete(self) -> bool:
        """Determine whether all target courses were scheduled.

        Returns:
            True if no unscheduled target courses remain.
        """
        return not self.unscheduled_courses

    @property
    def is_successful(self) -> bool:
        """Determine whether generation produced a complete, valid plan.

        Returns:
            True if all target courses were scheduled and
            the academic plan passed validation.
        """
        return (
            self.is_complete
            and self.validation_result.is_valid
        )