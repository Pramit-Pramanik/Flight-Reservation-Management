from decimal import Decimal
from flight_reservation.trip import compare_flights, read_trip


def test_exact_group_budget_and_insufficient_seats():
    flights = [
        {"id": "cheap", "price": Decimal("1500.50"), "seats": 2},
        {"id": "fits", "price": Decimal("2000.50"), "seats": 3},
        {"id": "over", "price": Decimal("3000"), "seats": 5},
    ]
    fits, cheap, over = compare_flights(flights, 3, Decimal("6001.50"))
    assert fits["fits"] and fits["group_total"] == Decimal("6001.50")
    assert cheap["affordable"] and not cheap["enough"]
    assert over["enough"] and not over["affordable"]


def test_trip_inputs():
    assert read_trip({"travelers": "4", "budget": "10000"}) == (4, Decimal("10000"), "10000.00", None)
    assert read_trip({"budget": "0"})[:3] == (1, Decimal("0"), "0.00")
    assert read_trip({"travelers": "10"})[3]
    for bad in ("NaN", "Infinity", "-1", "12.345", "1E200"):
        assert read_trip({"budget": bad})[3]
