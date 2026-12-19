from decimal import Decimal
import re

import pytest

from flight_reservation.repository import ReservationError
from flight_reservation.web import create_app


class DemoRepository:
    def __init__(self):
        self.booked = {}

    def flights(self, q="", airline=""):
        return [] if q == "missing" else [
            {"id": "D1", "destination": "Kolkata", "airline": "Vistara", "seats": 100, "price": Decimal("2000")}
        ]

    def airline_names(self):
        return ["Vistara"]

    def bookings(self, owner):
        return list(self.booked.get(owner, {}).values())

    def book(self, owner, flight_id, seats):
        if flight_id != "D1" or not 1 <= seats <= 9:
            raise ReservationError("Invalid reservation.")
        self.booked.setdefault(owner, {})["TRIAL00001"] = {
            "pnr": "TRIAL00001", "destination": "Kolkata", "airline": "Vistara",
            "seats": seats, "total": Decimal("2000") * seats,
        }
        return "TRIAL00001"

    def cancel(self, owner, pnr):
        if pnr not in self.booked.get(owner, {}):
            raise ReservationError("No matching reservation in this account or browser session.")
        del self.booked[owner][pnr]


def token(client):
    html = client.get("/").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html)[1]


def test_view_shows_demo_data_and_no_store():
    app = create_app(DemoRepository())
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert "Kolkata" in response.get_data(as_text=True)
    assert "no payment or airline connection" in response.get_data(as_text=True)
    assert "no-store" in response.headers["Cache-Control"]
    assert "No flights match" in app.test_client().get("/?q=missing").get_data(as_text=True)


def test_booking_and_cancel_are_scoped_to_browser():
    app = create_app(DemoRepository())
    first, second = app.test_client(), app.test_client()
    assert first.post("/book", data={"flight_id": "D1", "seats": "1"}).status_code == 400
    result = first.post("/book", data={"flight_id": "D1", "seats": "2", "csrf_token": token(first)},
                        follow_redirects=True).get_data(as_text=True)
    assert "TRIAL00001" in result
    assert "4,000.00" in result
    assert "TRIAL00001" not in second.get("/").get_data(as_text=True)
    blocked = second.post("/cancel", data={"pnr": "TRIAL00001", "csrf_token": token(second)},
                          follow_redirects=True).get_data(as_text=True)
    assert "No matching reservation" in blocked
    assert "TRIAL00001" in first.get("/").get_data(as_text=True)
    removed = first.post("/cancel", data={"pnr": "TRIAL00001", "csrf_token": token(first)},
                         follow_redirects=True).get_data(as_text=True)
    assert "seats are available again" in removed
    assert "TRIAL00001" not in removed


def test_browser_reports_database_offline():
    class Offline(DemoRepository):
        def flights(self, q="", airline=""):
            raise ReservationError("Database unavailable.")
    response = create_app(Offline()).test_client().get("/")
    assert response.status_code == 503
    assert "The database is unavailable" in response.get_data(as_text=True)
