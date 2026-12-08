"""Represents the results of comparing academic planning algorithms."""

from dataclasses import dataclass

from models.plan_generation_result import PlanGenerationResult
from models.optimization_result import OptimizationResult
from models.plan_score import PlanScore
from models.optimization_preferences import OptimizationPreferences


@dataclass(frozen=True)
class PlanComparisonResult:
    """Stores the results of comparing two planning algorithms.

    Attributes:
        greedy_result: Result of greedy plan generation.
        greedy_score: Score of the greedy plan, if successful.
        optimized_result: Result of academic plan optimization.
        preferences: Preferences used to evaluate both plans.
    """

    greedy_result: PlanGenerationResult
    greedy_score: PlanScore | None
    optimized_result: OptimizationResult
    preferences: OptimizationPreferences

    @property
    def score_improvement(self) -> float | None:
        """Calculate the percentage improvement in weighted score.

        Returns:
            Percentage improvement, or None if a meaningful
            comparison cannot be calculated.
        """
        if (
            not self.greedy_result.is_successful
            or not self.optimized_result.is_successful
            or self.greedy_score is None
            or self.optimized_result.score is None
        ):
            return None

        greedy = self.greedy_score.calculate_weighted_score(
            self.preferences
        )

        optimized = (
            self.optimized_result.score.calculate_weighted_score(
                self.preferences
            )
        )

        # Avoid division by zero when the greedy score is zero.
        if greedy == 0:
            return None

        return (greedy - optimized) / greedy * 100