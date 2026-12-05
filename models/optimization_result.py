"""Results produced by academic plan optimization."""

from dataclasses import dataclass

from models.academic_plan import AcademicPlan
from models.plan_score import PlanScore
from models.validation_result import ValidationResult


@dataclass(frozen=True)
class OptimizationResult:
    """Represent the outcome of an academic plan optimization.

    Attributes:
        plan: Best valid academic plan discovered, if any.
        score: Optimization score of the best plan.
        validation_result: Validation result of the best plan.
        states_explored: Number of search states visited.
        valid_plans_found: Number of valid plans discovered
            during recursive search.
        search_completed: Whether the search finished without
            interruption.
    """

    plan: AcademicPlan | None
    score: PlanScore | None
    validation_result: ValidationResult | None

    states_explored: int = 0
    valid_plans_found: int = 0
    search_completed: bool = False

    cache_hits: int = 0
    cache_misses: int = 0

    @property
    def is_successful(self) -> bool:
        """Determine whether a valid academic plan was found.

        Returns:
            True if a valid plan and its score are available.
        """
        return (
            self.plan is not None
            and self.score is not None
            and self.validation_result is not None
            and self.validation_result.is_valid
        )

    @property
    def is_optimal(self) -> bool:
        """Determine whether a successful exhaustive search finished.

        Returns:
            True if a valid solution was found and the search
            completed.
        """
        return self.is_successful and self.search_completed

    @property
    def cache_hit_rate(self) -> float:
        """Calculate the percentage of successful cache lookups.

        Returns:
            Cache hit rate as a percentage between 0 and 100.
        """
        total_lookups = self.cache_hits + self.cache_misses

        if total_lookups == 0:
            return 0.0

        return self.cache_hits / total_lookups * 100