"""Tests for academic plan optimization preferences."""

from dataclasses import FrozenInstanceError

import pytest

from models.optimization_preferences import OptimizationPreferences


WEIGHT_FIELDS = [
    "early_graduation_weight",
    "workload_balance_weight",
    "unnecessary_courses_weight",
    "unnecessary_credits_weight",
    "heavy_workload_weight",
    "graduation_date_weight"
]


def test_default_preferences():
    """Verify that all default optimization weights are correct."""
    preferences = OptimizationPreferences()

    assert preferences.early_graduation_weight == 4
    assert preferences.workload_balance_weight == 4
    assert preferences.unnecessary_courses_weight == 5
    assert preferences.unnecessary_credits_weight == 5
    assert preferences.heavy_workload_weight == 3
    assert preferences.graduation_date_weight == 2


def test_custom_preferences():
    """Verify that all optimization weights can be customized."""
    preferences = OptimizationPreferences(
        early_graduation_weight=1,
        workload_balance_weight=2,
        unnecessary_courses_weight=3,
        unnecessary_credits_weight=4,
        heavy_workload_weight=5,
        graduation_date_weight=0
    )

    assert preferences.early_graduation_weight == 1
    assert preferences.workload_balance_weight == 2
    assert preferences.unnecessary_courses_weight == 3
    assert preferences.unnecessary_credits_weight == 4
    assert preferences.heavy_workload_weight == 5
    assert preferences.graduation_date_weight == 0


def test_partial_customization():
    """Verify that unspecified weights retain their defaults."""
    preferences = OptimizationPreferences(
        early_graduation_weight=2
    )

    assert preferences.early_graduation_weight == 2
    assert preferences.workload_balance_weight == 4
    assert preferences.unnecessary_courses_weight == 5
    assert preferences.unnecessary_credits_weight == 5
    assert preferences.heavy_workload_weight == 3
    assert preferences.graduation_date_weight == 2


def test_all_objectives_disabled():
    """Verify that every objective can be disabled."""
    preferences = OptimizationPreferences(
        **{field: 0 for field in WEIGHT_FIELDS}
    )

    assert all(
        getattr(preferences, field) == 0
        for field in WEIGHT_FIELDS
    )


def test_all_objectives_maximum():
    """Verify that every objective can receive maximum weight."""
    preferences = OptimizationPreferences(
        **{field: 5 for field in WEIGHT_FIELDS}
    )

    assert all(
        getattr(preferences, field) == 5
        for field in WEIGHT_FIELDS
    )


@pytest.mark.parametrize("field", WEIGHT_FIELDS)
@pytest.mark.parametrize("weight", [0, 1, 2, 3, 4, 5])
def test_valid_weights(field, weight):
    """Verify that every valid integer weight is accepted."""
    preferences = OptimizationPreferences(
        **{field: weight}
    )

    assert getattr(preferences, field) == weight


@pytest.mark.parametrize("field", WEIGHT_FIELDS)
@pytest.mark.parametrize("weight", [-1, 6])
def test_invalid_weight_range(field, weight):
    """Verify that out-of-range weights are rejected."""
    with pytest.raises(ValueError, match=field):
        OptimizationPreferences(
            **{field: weight}
        )


@pytest.mark.parametrize("field", WEIGHT_FIELDS)
@pytest.mark.parametrize(
    "weight",
    [1.5, 4.0, "4", None, True, False]
)
def test_invalid_weight_type(field, weight):
    """Verify that non-integer weights are rejected."""
    with pytest.raises(TypeError, match=field):
        OptimizationPreferences(
            **{field: weight}
        )


@pytest.mark.parametrize("field", WEIGHT_FIELDS)
def test_preferences_immutable(field):
    """Verify that preferences cannot change after initialization."""
    preferences = OptimizationPreferences()

    with pytest.raises(FrozenInstanceError):
        setattr(preferences, field, 0)


def test_preferences_equality():
    """Verify that identical preferences compare equally."""
    first = OptimizationPreferences()
    second = OptimizationPreferences()

    assert first == second


def test_preferences_inequality():
    """Verify that different preferences compare unequally."""
    first = OptimizationPreferences()
    second = OptimizationPreferences(
        early_graduation_weight=1
    )

    assert first != second


def test_preferences_independent():
    """Verify that customized preferences do not change defaults."""
    custom = OptimizationPreferences(
        early_graduation_weight=1
    )

    default = OptimizationPreferences()

    assert custom.early_graduation_weight == 1
    assert default.early_graduation_weight == 4


def test_preferences_hashable():
    """Verify that immutable preferences can be used in sets."""
    first = OptimizationPreferences()
    second = OptimizationPreferences()

    preferences = {first, second}

    assert len(preferences) == 1