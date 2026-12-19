from decimal import Decimal

import pytest

from flight_reservation.catalog import code, fare, load_catalog


def test_original_catalog_uses_text_ids_and_decimal_fares():
    airlines, routes = load_catalog()
    assert len(airlines) == 3
    assert len(routes) == 9
    assert airlines[0] == ("A01", "Vistara")
    assert routes[0] == ("D1", "A01", "Kolkata", 100, Decimal("2000"))
    assert {route[1] for route in routes} == {airline[0] for airline in airlines}


@pytest.mark.parametrize("value", ["NaN", "Infinity", "0", "-5", "1.234", "10000000000"])
def test_invalid_prices(value):
    with pytest.raises(ValueError):
        fare(value)


def test_invalid_code():
    with pytest.raises(ValueError):
        code("D 1")
    assert code(" d-1 ") == "D-1"
