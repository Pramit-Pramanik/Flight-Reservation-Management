from decimal import Decimal
import os

import pytest
from werkzeug.security import generate_password_hash

from flight_reservation.repository import Repository, ReservationError, Settings
from flight_reservation.web import create_app
from test_web import DemoRepository, token


class Inventory(DemoRepository):
    def __init__(self):
        super().__init__()
        self.changed = []

    def admin_flights(self):
        return []

    def list_airlines(self):
        return [{"code": "A01", "name": "Vistara"}]

    def add_flight(self, *values):
        self.changed.append(("add", *values))

    def update_flight(self, *values):
        self.changed.append(("edit", *values))


def test_admin_browsers_are_isolated_and_protected():
    repo = Inventory()
    app = create_app(repo)
    app.config["FLIGHT_ADMIN_HASH"] = generate_password_hash("test-only-long-password")
    admin, visitor = app.test_client(), app.test_client()
    form = {"flight_id": "TEST", "airline": "A01", "destination": "Pune", "seats": "12", "price": "990.50"}
    assert "Add a flight" not in visitor.get("/admin/").get_data(as_text=True)
    assert visitor.post("/admin/save", data=dict(form, csrf_token=token(visitor))).status_code == 403
    assert admin.post("/admin/", data={"password": "test-only-long-password"}).status_code == 400
    assert admin.post("/admin/", data={"password": "wrong", "csrf_token": token(admin)}).status_code == 401
    assert admin.post("/admin/", data={"password": "test-only-long-password", "csrf_token": token(admin)}).status_code == 303
    assert "Add a flight" in admin.get("/admin/").get_data(as_text=True)
    assert admin.post("/admin/save", data=form).status_code == 400
    result = admin.post("/admin/save", data=dict(form, csrf_token=token(admin)), follow_redirects=True)
    assert "Flight added." in result.get_data(as_text=True)
    assert admin.post("/admin/save", data=dict(form, existing="TEST", original_seats="12", csrf_token=token(admin))).status_code == 303
    assert [change[0] for change in repo.changed] == ["add", "edit"]
    assert admin.post("/admin/sign-out", data={"csrf_token": token(admin)}).status_code == 303
    assert admin.post("/admin/save", data=dict(form, csrf_token=token(admin))).status_code == 403


@pytest.mark.skipif(os.environ.get("RUN_MYSQL_TESTS") != "1", reason="requires disposable demo MySQL")
def test_admin_mysql_edits_protect_bookings_and_inventory():
    repo = Repository(Settings.from_env())
    route, owner = "ADMIN-QA-ONLY", "demo:admin-workflow-test"
    repo.add_flight(route, "A01", "Admin QA route", 2, "987.25")
    pnr = None
    try:
        pnr = repo.book(owner, route, 1)
        with pytest.raises(ReservationError, match="Seat availability changed"):
            repo.update_flight(route, "A01", "Admin QA route", 2, "1000", 2)
        with pytest.raises(ReservationError, match="existing reservations"):
            repo.update_flight(route, "A01", "Admin QA edited", 1, "1000", 1)
        repo.update_flight(route, "A01", "Admin QA route", 3, "1100", 1)
        assert repo.bookings(owner, pnr)[0]["total"] == Decimal("987.25")
        assert repo.flights(route)[0]["price"] == Decimal("1100")
        repo.cancel(owner, pnr)
        pnr = None
        assert repo.flights(route)[0]["seats"] == 4
        repo.update_flight(route, "A01", "Admin QA edited", 4, "1100", 4)
        assert repo.flights(route)[0]["destination"] == "Admin QA edited"
    finally:
        if pnr:
            repo.cancel(owner, pnr)
        repo.delete_flight(route)
