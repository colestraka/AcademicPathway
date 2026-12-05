"""Represent configurable academic plan optimization preferences."""

from dataclasses import dataclass, fields


@dataclass(frozen=True)
class OptimizationPreferences:
    """Store relative priorities for academic plan optimization.

    Each weight must be an integer between 0 and 5.
    Higher weights indicate more important objectives,
    while a weight of zero disables an objective.

    Attributes:
        early_graduation_weight: Importance of graduating early.
        workload_balance_weight: Importance of balanced semesters.
        unnecessary_courses_weight: Importance of avoiding extra courses.
        unnecessary_credits_weight: Importance of avoiding extra credits.
        heavy_workload_weight: Importance of avoiding heavy semesters.
        graduation_date_weight: Importance of finishing near the
            desired graduation date.
    """

    early_graduation_weight: int = 4
    workload_balance_weight: int = 4
    unnecessary_courses_weight: int = 5
    unnecessary_credits_weight: int = 5
    heavy_workload_weight: int = 3
    graduation_date_weight: int = 2

    def __post_init__(self) -> None:
        """Validate all optimization weights.

        Raises:
            TypeError: If a weight is not an integer.
            ValueError: If a weight is outside the range of 0 to 5.
        """
        for field in fields(self):
            weight = getattr(self, field.name)

            # Reject Boolean values even though bool inherits from int.
            if type(weight) is not int:
                raise TypeError(
                    f"{field.name} must be an integer."
                )

            if not 0 <= weight <= 5:
                raise ValueError(
                    f"{field.name} must be between 0 and 5."
                )