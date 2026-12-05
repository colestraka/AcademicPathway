"""Represent normalized academic plan optimization penalties."""

from dataclasses import dataclass, fields
from math import isfinite, isclose

from models.optimization_preferences import OptimizationPreferences


@dataclass(frozen=True)
class PlanScore:
    """Store individual penalties for an academic plan.

    Each penalty must be a finite number between 0 and 1.
    Lower penalties represent more desirable outcomes.

    Attributes:
        early_graduation_penalty: Penalty for time required to graduate.
        workload_balance_penalty: Penalty for uneven semester workloads.
        unnecessary_courses_penalty: Penalty for additional courses.
        unnecessary_credits_penalty: Penalty for additional credits.
        heavy_workload_penalty: Penalty for demanding semester workloads.
        graduation_date_penalty: Penalty for deviation from the
            desired graduation date.
    """

    early_graduation_penalty: float
    workload_balance_penalty: float
    unnecessary_courses_penalty: float
    unnecessary_credits_penalty: float
    heavy_workload_penalty: float
    graduation_date_penalty: float

    def __post_init__(self) -> None:
        """Validate all normalized penalty values.

        Raises:
            TypeError: If a penalty is not a number.
            ValueError: If a penalty is not finite or is outside
                the range of 0 to 1.
        """
        for field in fields(self):
            penalty = getattr(self, field.name)

            if type(penalty) not in (int, float):
                raise TypeError(
                    f"{field.name} must be a number."
                )

            if not 0 <= penalty <= 1 or not isfinite(penalty):
                raise ValueError(
                    f"{field.name} must be finite and "
                    f"between 0 and 1."
                )

    def calculate_weighted_score(
        self,
        preferences: OptimizationPreferences
    ) -> float:
        """Calculate the overall weighted penalty score.

        Args:
            preferences: Optimization weights used to evaluate
                the individual penalties.

        Returns:
            A normalized score between 0 and 1. Lower scores
            represent more desirable plans. Returns zero when
            all optimization objectives are disabled.

        Raises:
            TypeError: If preferences is not an
                OptimizationPreferences object.
        """
        if not isinstance(preferences, OptimizationPreferences):
            raise TypeError(
                "Preferences must be an OptimizationPreferences object."
            )

        weighted_penalties = [
            (
                self.early_graduation_penalty,
                preferences.early_graduation_weight
            ),
            (
                self.workload_balance_penalty,
                preferences.workload_balance_weight
            ),
            (
                self.unnecessary_courses_penalty,
                preferences.unnecessary_courses_weight
            ),
            (
                self.unnecessary_credits_penalty,
                preferences.unnecessary_credits_weight
            ),
            (
                self.heavy_workload_penalty,
                preferences.heavy_workload_weight
            ),
            (
                self.graduation_date_penalty,
                preferences.graduation_date_weight
            )
        ]

        total_weight = sum(
            weight for _, weight in weighted_penalties
        )

        # Avoid division by zero when every objective is disabled.
        if total_weight == 0:
            return 0.0

        total_penalty = sum(
            penalty * weight
            for penalty, weight in weighted_penalties
        )

        return total_penalty / total_weight

    def is_better_than(
        self,
        other: "PlanScore",
        preferences: OptimizationPreferences
    ) -> bool:
        """Determine whether this score is better than another score.

        Scores are compared using the provided optimization
        preferences. Small floating-point differences are treated
        as equivalent to prevent insignificant numerical errors
        from influencing optimization decisions.

        Args:
            other: Plan score being compared against this score.
            preferences: Optimization weights used for comparison.

        Returns:
            True if this score is meaningfully lower than the
            other score, otherwise False.

        Raises:
            TypeError: If other is not a PlanScore or preferences
                is not an OptimizationPreferences object.
        """
        if not isinstance(other, PlanScore):
            raise TypeError(
                "Other score must be a PlanScore object."
            )

        current_score = self.calculate_weighted_score(
            preferences
        )

        other_score = other.calculate_weighted_score(
            preferences
        )

        # Treat insignificant floating-point differences as ties.
        if isclose(
            current_score,
            other_score,
            rel_tol=0.0,
            abs_tol=1e-9
        ):
            return False

        return current_score < other_score