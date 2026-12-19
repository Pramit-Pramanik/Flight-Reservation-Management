"""Local Flask showcase for the same MySQL reservation service."""

from hmac import compare_digest
import os
import secrets

from flask import Flask, abort, flash, get_flashed_messages, redirect, render_template, request, session, url_for

from .catalog import ROOT, AIRPORT_CODES, code
from .repository import Repository, ReservationError, Settings


def create_app(repository=None):
    app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
    app.config.update(SECRET_KEY=os.environ.get("FLIGHT_SECRET_KEY") or secrets.token_hex(32),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=os.getenv("FLIGHT_HTTPS") == "1", MAX_CONTENT_LENGTH=4096)
    repo = repository if repository is not None else Repository(Settings.from_env())

    def demo_session():
        if "owner" not in session:
            session["owner"] = "demo:" + secrets.token_hex(16)
            session["csrf"] = secrets.token_hex(32)
        return session["owner"], session["csrf"]

    def protected_owner():
        owner, token = demo_session()
        provided = request.form.get("csrf_token", "")
        if not compare_digest(token.encode(), provided.encode()):
            abort(400)
        return owner

    @app.get("/")
    def index():
        owner, token = demo_session()
        q = request.args.get("q", "").strip()[:100]
        airline = request.args.get("airline", "").strip()[:100]
        notices = dict(get_flashed_messages(with_categories=True))
        try:
            rows = repo.flights(q, airline)
            airlines = repo.airline_names()
            bookings = repo.bookings(owner)
            online = True
        except ReservationError:
            rows, airlines, bookings, online = [], [], [], False
        return render_template("index.html", flights=rows, q=q, airline=airline, airlines=airlines,
                               bookings=bookings, notice=notices.get("notice"), error=notices.get("error"),
                               db_online=online, csrf_token=token, airport_codes=AIRPORT_CODES), 200 if online else 503

    @app.post("/book")
    def book():
        owner = protected_owner()
        try:
            flight_id = code(request.form.get("flight_id", ""))
            seats = int(request.form.get("seats", ""))
            pnr = repo.book(owner, flight_id, seats)
            flash(f"Demo reservation saved. Reference: {pnr}.", "notice")
        except (ReservationError, ValueError) as exc:
            flash(str(exc) if isinstance(exc, ReservationError) else "Choose a valid flight and seat count.", "error")
        return redirect(url_for("index", _anchor="bookings"), code=303)

    @app.post("/cancel")
    def cancel():
        owner = protected_owner()
        try:
            repo.cancel(owner, request.form.get("pnr", ""))
            flash("Demo reservation cancelled; the seats are available again.", "notice")
        except ReservationError as exc:
            flash(str(exc), "error")
        return redirect(url_for("index", _anchor="bookings"), code=303)

    @app.after_request
    def prevent_shared_caching(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
