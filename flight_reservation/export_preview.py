"""Export a read-only, public catalogue using the same template and source CSVs."""

import argparse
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
    app = create_app(repository=object())  # Export never opens a MySQL connection.
    with app.app_context():
        html = render_template("index.html", preview=True, flights=flights, q="", airline="",
                               airlines=sorted(carriers.values()), bookings=[], notice=None, error=None,
                               db_online=True, airport_codes=AIRPORT_CODES)
    assets = destination / "static"
    assets.mkdir(parents=True, exist_ok=True)
    (destination / "index.html").write_text(html, encoding="utf-8")
    (destination / ".nojekyll").touch()
    for name in ("app.css", "demo.js", "flight-motion.js", "flight-etch.svg", "manrope-variable.ttf", "manrope-OFL.txt"):
        shutil.copyfile(ROOT / "static" / name, assets / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="directory for the standalone preview")
    export(parser.parse_args().output)
