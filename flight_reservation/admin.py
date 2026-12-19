"""Local, owner-provisioned flight administration."""
from getpass import getpass
from hashlib import sha256
import os
import time

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .catalog import ROOT
from .repository import ReservationError


PASSWORD_FILE = ROOT / ".local" / "flight-admin.hash"


def set_password():
    password = getpass("New Flight Desk admin password (12–128 characters): ")
    if not 12 <= len(password) <= 128 or password != getpass("Repeat password: "):
        raise SystemExit("Passwords must match and be 12–128 characters.")
    PASSWORD_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = PASSWORD_FILE.with_suffix(".tmp")
    temporary.write_text(generate_password_hash(password), encoding="utf-8")
    temporary.replace(PASSWORD_FILE)
    print("Password saved. Sign in from Flight Desk; no restart is needed.")


def register_admin(app, repo, protected_owner, demo_session):
    admin = Blueprint("admin", __name__, url_prefix="/admin")

    def password_hash():
        configured = app.config.get("FLIGHT_ADMIN_HASH") or os.environ.get("FLIGHT_ADMIN_HASH")
        if configured:
            return configured
        try:
            return PASSWORD_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def password_version(value):
        return sha256(value.encode()).hexdigest()

    def signed_in(value):
        stamp = session.get("flight_admin")
        return bool(value and stamp and stamp[0] == password_version(value) and stamp[1] > time.time())

    def require_admin():
        if not signed_in(password_hash()):
            abort(403)
        protected_owner()

    @admin.route("/", methods=["GET", "POST"])
    def index():
        credential = password_hash()
        _, csrf = demo_session()
        if request.method == "POST":
            protected_owner()
            candidate = request.form.get("password", "")
            if credential and 0 < len(candidate) <= 128 and check_password_hash(credential, candidate):
                session["flight_admin"] = (password_version(credential), time.time() + 3600)
                session.pop("csrf", None)
                return redirect(url_for("admin.index"), code=303)
            return render_template("admin.html", csrf_token=csrf, configured=bool(credential),
                                   error="The admin password was not accepted."), 401
        if not signed_in(credential):
            return render_template("admin.html", csrf_token=csrf, configured=bool(credential))
        try:
            return render_template("admin.html", csrf_token=csrf, active=True, flights=repo.admin_flights(),
                                   airlines=repo.list_airlines())
        except ReservationError as exc:
            return render_template("admin.html", csrf_token=csrf, active=True, error=str(exc)), 503

    @admin.post("/sign-out")
    def sign_out():
        protected_owner()
        session.pop("flight_admin", None)
        session.pop("csrf", None)
        return redirect(url_for("admin.index"), code=303)

    @admin.post("/save")
    def save():
        require_admin()
        values = request.form
        existing = values.get("existing", "")
        try:
            seats = int(values.get("seats", ""))
            if existing:
                repo.update_flight(existing, values.get("airline", ""), values.get("destination", ""),
                                   seats, values.get("price", ""), int(values.get("original_seats", "")))
            else:
                repo.add_flight(values.get("flight_id", ""), values.get("airline", ""),
                                values.get("destination", "").strip(), seats, values.get("price", ""))
            flash("Flight updated." if existing else "Flight added.", "notice")
        except ValueError:
            flash("Check the flight code, destination, available seats and fare.", "error")
        except ReservationError as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.index"), code=303)

    app.register_blueprint(admin)


if __name__ == "__main__":
    set_password()
