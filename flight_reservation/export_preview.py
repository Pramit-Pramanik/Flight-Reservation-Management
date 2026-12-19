"""Export the public browser-only flight demo from source CSVs, without connecting to MySQL."""

import argparse
import json
from pathlib import Path
import shutil

from flask import render_template

from .catalog import AIRPORT_CODES, ROOT, load_catalog
from .web import create_app


def export(destination):
    destination = Path(destination)
    airlines, routes = load_catalog()
    carriers = dict(airlines)
    flights = [
        dict(id=key, destination=city, airline=carriers[airline], seats=seats, price=price)
        for key, airline, city, seats, price in routes
    ]
    flights.sort(key=lambda row: (row["destination"], row["price"], row["id"]))
    airline_names = sorted(carriers.values())
    app = create_app(repository=object())  # Export never opens a MySQL connection.
    with app.app_context():
        html = render_template("index.html", preview=True, flights=flights, q="", airline="",
                               airlines=airline_names, bookings=[], notice=None, error=None,
                               travelers=1, budget_text="",
                               db_online=True, airport_codes=AIRPORT_CODES)
        admin_html = render_template("public_admin.html")
        live_html = render_template("live_flights.html")
    assets = destination / "static"
    assets.mkdir(parents=True, exist_ok=True)
    (destination / "index.html").write_text(html, encoding="utf-8")
    (destination / "admin.html").write_text(admin_html, encoding="utf-8")
    (destination / "live.html").write_text(live_html, encoding="utf-8")
    (assets / "catalog.json").write_text(json.dumps({
        "airlines": airline_names,
        "flights": [dict(row, price=float(row["price"])) for row in flights],
    }, ensure_ascii=False), encoding="utf-8")
    (destination / ".nojekyll").touch()
    for name in ("app.css", "admin.css", "demo.js", "public-admin.js", "public-bookings.js", "live-flights.js", "live-flights.css", "flight-motion.js", "flight-etch.svg", "manrope-variable.ttf", "manrope-OFL.txt"):
        shutil.copyfile(ROOT / "static" / name, assets / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="directory for the standalone preview")
    export(parser.parse_args().output)
