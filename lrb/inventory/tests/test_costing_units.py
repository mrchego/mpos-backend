"""Pure tests: no database."""
from decimal import Decimal as D

import pytest

from lrb.core.exceptions import AppValidationError
from lrb.core.quantity import validate_quantity, validate_unit_cost
from lrb.core.units import convert_quantity, get_unit
from lrb.inventory.costing import weighted_average_cost


def test_average_cost_blends_old_and_new_stock():
    # 10 l at 100 + 10 l at 120 -> 110
    assert weighted_average_cost(
        on_hand=D(10), average_cost=D(100), incoming_quantity=D(10), incoming_cost=D(120)
    ) == D("110.000000")


def test_average_cost_when_empty_is_incoming_cost():
    assert weighted_average_cost(
        on_hand=D(0), average_cost=D(999), incoming_quantity=D(5), incoming_cost=D("0.12")
    ) == D("0.120000")


def test_average_cost_ignores_old_average_when_oversold():
    assert weighted_average_cost(
        on_hand=D(-3), average_cost=D(50), incoming_quantity=D(5), incoming_cost=D(10)
    ) == D("10.000000")


def test_average_cost_keeps_six_places():
    got = weighted_average_cost(
        on_hand=D(1), average_cost=D(1), incoming_quantity=D(2), incoming_cost=D(1) / D(3)
    )
    assert got == D("0.555556")


def test_units_convert_inside_a_dimension():
    assert convert_quantity(D(2), from_unit="l", to_unit="ml") == D(2000)
    assert convert_quantity(D(250), from_unit="g", to_unit="kg") == D("0.25")


def test_units_refuse_across_dimensions_and_unknown_codes():
    with pytest.raises(AppValidationError):
        convert_quantity(D(1), from_unit="kg", to_unit="l")
    with pytest.raises(AppValidationError):
        get_unit("ltr")


@pytest.mark.parametrize("bad", ["abc", "NaN", "Infinity", -1, 0, "1.0001", "1" + "0" * 12])
def test_quantity_rejects_bad_input(bad):
    with pytest.raises(AppValidationError):
        validate_quantity(value=bad)


def test_quantity_accepts_three_places_and_zero_when_allowed():
    assert validate_quantity(value="0.250") == D("0.250")
    assert validate_quantity(value=0, allow_zero=True) == D("0.000")


def test_unit_cost_keeps_fractions_of_a_shilling():
    assert validate_unit_cost(value="0.12") == D("0.120000")
    with pytest.raises(AppValidationError):
        validate_unit_cost(value="0.1234567")
    with pytest.raises(AppValidationError):
        validate_unit_cost(value=-1)
