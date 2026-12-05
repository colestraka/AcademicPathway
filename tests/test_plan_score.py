"""Tests for academic plan optimization scores."""

from dataclasses import FrozenInstanceError

import pytest

from models.optimization_preferences import OptimizationPreferences
from models.plan_score import PlanScore


PENALTY_FIELDS = [
    "early_graduation_penalty",
    "workload_balance_penalty",
    "unnecessary_courses_penalty",
    "unnecessary_credits_penalty",
    "heavy_workload_penalty",
    "graduation_date_penalty"
]

WEIGHT_FIELDS = [
    "early_graduation_weight",
    "workload_balance_weight",
    "unnecessary_courses_weight",
    "unnecessary_credits_weight",
    "heavy_workload_weight",
    "graduation_date_weight"
]


@pytest.fixture
def sample_score():
    """Create a sample plan score."""
    return PlanScore(
        early_graduation_penalty=0.25,
        workload_balance_penalty=0.20,
        unnecessary_courses_penalty=0.0,
        unnecessary_credits_penalty=0.0,
        heavy_workload_penalty=0.50,
        graduation_date_penalty=0.50
    )


@pytest.fixture
def zero_penalties():
    """Create a dictionary containing zero-valued penalties."""
    return {
        field: 0.0
        for field in PENALTY_FIELDS
    }


@pytest.fixture
def zero_weights():
    """Create a dictionary containing zero-valued weights."""
    return {
        field: 0
        for field in WEIGHT_FIELDS
    }


def test_plan_score_creation(sample_score):
    """Verify that penalties are stored correctly."""
    assert sample_score.early_graduation_penalty == 0.25
    assert sample_score.workload_balance_penalty == 0.20
    assert sample_score.unnecessary_courses_penalty == 0.0
    assert sample_score.unnecessary_credits_penalty == 0.0
    assert sample_score.heavy_workload_penalty == 0.50
    assert sample_score.graduation_date_penalty == 0.50


@pytest.mark.parametrize("field", PENALTY_FIELDS)
@pytest.mark.parametrize("penalty", [0, 0.25, 0.5, 0.75, 1])
def test_valid_penalties(field, penalty, zero_penalties):
    """Verify that valid normalized penalties are accepted."""
    zero_penalties[field] = penalty

    score = PlanScore(**zero_penalties)

    assert getattr(score, field) == penalty


@pytest.mark.parametrize("field", PENALTY_FIELDS)
@pytest.mark.parametrize("penalty", [-0.01, 1.01])
def test_invalid_penalty_range(field, penalty, zero_penalties):
    """Verify that out-of-range penalties are rejected."""
    zero_penalties[field] = penalty

    with pytest.raises(ValueError, match=field):
        PlanScore(**zero_penalties)


@pytest.mark.parametrize("field", PENALTY_FIELDS)
@pytest.mark.parametrize(
    "penalty",
    [float("nan"), float("inf"), float("-inf")]
)
def test_nonfinite_penalties(field, penalty, zero_penalties):
    """Verify that nonfinite penalties are rejected."""
    zero_penalties[field] = penalty

    with pytest.raises(ValueError, match=field):
        PlanScore(**zero_penalties)


@pytest.mark.parametrize("field", PENALTY_FIELDS)
@pytest.mark.parametrize("penalty", ["0.5", None, True, False])
def test_invalid_penalty_type(field, penalty, zero_penalties):
    """Verify that invalid penalty types are rejected."""
    zero_penalties[field] = penalty

    with pytest.raises(TypeError, match=field):
        PlanScore(**zero_penalties)


@pytest.mark.parametrize("field", PENALTY_FIELDS)
def test_plan_score_immutable(field, sample_score):
    """Verify that penalties cannot change after initialization."""
    with pytest.raises(FrozenInstanceError):
        setattr(sample_score, field, 1.0)


def test_default_weighted_score(sample_score):
    """Verify scoring with default optimization preferences."""
    preferences = OptimizationPreferences()

    result = sample_score.calculate_weighted_score(preferences)

    assert result == pytest.approx(4.30 / 23)


def test_custom_weighted_score(sample_score):
    """Verify scoring with customized optimization preferences."""
    preferences = OptimizationPreferences(
        early_graduation_weight=5,
        workload_balance_weight=2,
        unnecessary_courses_weight=1,
        unnecessary_credits_weight=1,
        heavy_workload_weight=4,
        graduation_date_weight=3
    )

    result = sample_score.calculate_weighted_score(preferences)

    assert result == pytest.approx(5.15 / 16)


def test_zero_penalties(zero_penalties):
    """Verify that a plan without penalties receives zero."""
    score = PlanScore(**zero_penalties)
    preferences = OptimizationPreferences()

    assert score.calculate_weighted_score(preferences) == 0.0


def test_maximum_penalties():
    """Verify that maximum penalties produce a score of one."""
    score = PlanScore(
        **{field: 1.0 for field in PENALTY_FIELDS}
    )

    preferences = OptimizationPreferences()

    assert score.calculate_weighted_score(preferences) == 1.0


def test_all_objectives_disabled(sample_score, zero_weights):
    """Verify that disabled objectives do not cause division by zero."""
    preferences = OptimizationPreferences(**zero_weights)

    assert sample_score.calculate_weighted_score(preferences) == 0.0


@pytest.mark.parametrize(
    "penalty_field, weight_field",
    list(zip(PENALTY_FIELDS, WEIGHT_FIELDS))
)
def test_single_enabled_objective(
    penalty_field,
    weight_field,
    zero_penalties,
    zero_weights
):
    """Verify that each weight controls its corresponding penalty."""
    zero_penalties[penalty_field] = 0.75
    zero_weights[weight_field] = 5

    score = PlanScore(**zero_penalties)
    preferences = OptimizationPreferences(**zero_weights)

    assert score.calculate_weighted_score(
        preferences
    ) == pytest.approx(0.75)


def test_disabled_objective_ignored(
    zero_penalties,
    zero_weights
):
    """Verify that disabled objectives contribute no penalty."""
    zero_penalties["early_graduation_penalty"] = 1.0
    zero_penalties["workload_balance_penalty"] = 0.25

    zero_weights["workload_balance_weight"] = 5

    score = PlanScore(**zero_penalties)
    preferences = OptimizationPreferences(**zero_weights)

    assert score.calculate_weighted_score(
        preferences
    ) == pytest.approx(0.25)


@pytest.mark.parametrize("preferences", [None, {}, "default", 5])
def test_invalid_preferences(sample_score, preferences):
    """Verify that invalid preference objects are rejected."""
    with pytest.raises(TypeError):
        sample_score.calculate_weighted_score(preferences)


def test_score_normalized(sample_score):
    """Verify that the overall score remains normalized."""
    preferences = OptimizationPreferences()

    result = sample_score.calculate_weighted_score(preferences)

    assert 0.0 <= result <= 1.0


def test_lower_penalties_produce_better_score():
    """Verify that lower penalties produce a preferable score."""
    better = PlanScore(
        **{field: 0.2 for field in PENALTY_FIELDS}
    )

    worse = PlanScore(
        **{field: 0.8 for field in PENALTY_FIELDS}
    )

    preferences = OptimizationPreferences()

    assert (
        better.calculate_weighted_score(preferences)
        < worse.calculate_weighted_score(preferences)
    )


def test_equal_penalties_produce_equal_score():
    """Verify that identical penalties produce identical scores."""
    first = PlanScore(
        **{field: 0.5 for field in PENALTY_FIELDS}
    )

    second = PlanScore(
        **{field: 0.5 for field in PENALTY_FIELDS}
    )

    preferences = OptimizationPreferences()

    assert (
        first.calculate_weighted_score(preferences)
        == second.calculate_weighted_score(preferences)
    )


def test_score_recalculated_with_different_preferences(sample_score):
    """Verify that a score can be evaluated using different weights."""
    first = OptimizationPreferences(
        early_graduation_weight=5,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    second = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=5,
        graduation_date_weight=0
    )

    assert sample_score.calculate_weighted_score(
        first
    ) == pytest.approx(0.25)

    assert sample_score.calculate_weighted_score(
        second
    ) == pytest.approx(0.50)

def create_uniform_score(penalty: float) -> PlanScore:
    """Create a PlanScore with identical penalties for all objectives.

    Args:
        penalty: Penalty assigned to every optimization objective.

    Returns:
        A PlanScore with uniform penalty values.
    """
    return PlanScore(
        early_graduation_penalty=penalty,
        workload_balance_penalty=penalty,
        unnecessary_courses_penalty=penalty,
        unnecessary_credits_penalty=penalty,
        heavy_workload_penalty=penalty,
        graduation_date_penalty=penalty
    )

# Plan comparison tests

@pytest.mark.parametrize(
    "first, second, expected",
    [
        (0.2, 0.8, True),
        (0.8, 0.2, False),
        (0.5, 0.5, False),
        (0.0, 1.0, True),
        (1.0, 0.0, False),
        (0.0, 0.0, False),
        (1.0, 1.0, False),
        (0.3, 0.4, True),
        (0.4, 0.3, False)
    ]
)
def test_is_better_than_basic(
    first,
    second,
    expected
):
    """Verify comparisons between different weighted scores."""
    first_score = create_uniform_score(first)
    second_score = create_uniform_score(second)

    preferences = OptimizationPreferences()

    assert first_score.is_better_than(
        second_score,
        preferences
    ) is expected


def test_is_better_than_self():
    """Verify that a score is not better than itself."""
    score = create_uniform_score(0.5)

    assert not score.is_better_than(
        score,
        OptimizationPreferences()
    )

@pytest.mark.parametrize(
    "first, second, expected",
    [
        (0.1 + 0.2, 0.3, False),
        (0.3, 0.1 + 0.2, False),
        (0.5, 0.5 + 1e-10, False),
        (0.5 + 1e-10, 0.5, False),
        (0.5, 0.5 + 1e-8, True),
        (0.5 + 1e-8, 0.5, False),
        (0.0, 1e-10, False),
        (0.0, 1e-8, True)
    ]
)
def test_is_better_than_floating_point(
    first,
    second,
    expected
):
    """Verify that insignificant differences are treated as ties."""
    first_score = create_uniform_score(first)
    second_score = create_uniform_score(second)

    preferences = OptimizationPreferences()

    assert first_score.is_better_than(
        second_score,
        preferences
    ) is expected

def test_is_better_than_preference_dependent():
    """Verify that preferences can change the preferred plan."""
    early_plan = PlanScore(
        early_graduation_penalty=0.2,
        workload_balance_penalty=0.8,
        unnecessary_courses_penalty=0.4,
        unnecessary_credits_penalty=0.4,
        heavy_workload_penalty=0.8,
        graduation_date_penalty=0.8
    )

    balanced_plan = PlanScore(
        early_graduation_penalty=0.8,
        workload_balance_penalty=0.2,
        unnecessary_courses_penalty=0.4,
        unnecessary_credits_penalty=0.4,
        heavy_workload_penalty=0.2,
        graduation_date_penalty=0.2
    )

    early_preferences = OptimizationPreferences(
        early_graduation_weight=5,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    balanced_preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=5,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    assert early_plan.is_better_than(
        balanced_plan,
        early_preferences
    )

    assert balanced_plan.is_better_than(
        early_plan,
        balanced_preferences
    )


def test_is_better_than_zero_weights():
    """Verify that all plans tie when every objective is disabled."""
    preferences = OptimizationPreferences(
        early_graduation_weight=0,
        workload_balance_weight=0,
        unnecessary_courses_weight=0,
        unnecessary_credits_weight=0,
        heavy_workload_weight=0,
        graduation_date_weight=0
    )

    first_score = create_uniform_score(0.0)
    second_score = create_uniform_score(1.0)

    assert not first_score.is_better_than(
        second_score,
        preferences
    )

    assert not second_score.is_better_than(
        first_score,
        preferences
    )

@pytest.mark.parametrize(
    "other",
    [
        None,
        0.5,
        1,
        "invalid",
        [],
        {},
        True
    ]
)
def test_is_better_than_invalid_score(other):
    """Verify that invalid comparison objects are rejected."""
    score = create_uniform_score(0.5)

    with pytest.raises(
        TypeError,
        match="Other score must be a PlanScore"
    ):
        score.is_better_than(
            other,
            OptimizationPreferences()
        )


@pytest.mark.parametrize(
    "preferences",
    [
        None,
        5,
        "invalid",
        [],
        {},
        True
    ]
)
def test_is_better_than_invalid_preferences(
    preferences
):
    """Verify that invalid optimization preferences are rejected."""
    first_score = create_uniform_score(0.2)
    second_score = create_uniform_score(0.8)

    with pytest.raises(TypeError):
        first_score.is_better_than(
            second_score,
            preferences
        )

def test_is_better_than_asymmetric():
    """Verify that two scores cannot both be better than each other."""
    first_score = create_uniform_score(0.2)
    second_score = create_uniform_score(0.8)

    preferences = OptimizationPreferences()

    assert first_score.is_better_than(
        second_score,
        preferences
    )

    assert not second_score.is_better_than(
        first_score,
        preferences
    )


def test_is_better_than_transitive():
    """Verify transitivity for strictly better scores."""
    first_score = create_uniform_score(0.2)
    second_score = create_uniform_score(0.5)
    third_score = create_uniform_score(0.8)

    preferences = OptimizationPreferences()

    assert first_score.is_better_than(
        second_score,
        preferences
    )

    assert second_score.is_better_than(
        third_score,
        preferences
    )

    assert first_score.is_better_than(
        third_score,
        preferences
    )