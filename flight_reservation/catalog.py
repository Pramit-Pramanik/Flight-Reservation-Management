"""Load the original project data and validate it before seeding MySQL."""

import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent

AIRPORT_CODES = {"Kolkata": "CCU", "Delhi": "DEL", "Bangalore": "BLR"}


def code(value, limit=16):
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]*", value) or len(value) > limit:
        raise ValueError("Use a valid code with letters, digits or hyphens.")
    return value


def fare(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite() or not 0 < result <= Decimal("9999999999.99") or result != result.quantize(Decimal(".01")):
            raise ValueError("Enter a positive fare with at most two decimal places.")
    except InvalidOperation as exc:
        raise ValueError("Enter a valid fare.") from exc
    return result


def load_catalog(root=ROOT):
    with (root / "Airline_Data.csv").open(newline="", encoding="utf-8-sig") as file:
        airlines = [(code(row["A_No"], 12), row["A_name"].strip()) for row in csv.DictReader(file)]
    with (root / "Destination_Data.csv").open(newline="", encoding="utf-8-sig") as file:
        routes = [
            (code(row["D_No"]), code(row["A_No"], 12), row["Dest_Name"].strip(),
             int(row["Total_Seats"]), fare(row["Price"]))
            for row in csv.DictReader(file)
        ]
    ids = {key for key, _ in airlines}
    if len(ids) != len(airlines) or len({name.casefold() for _, name in airlines}) != len(airlines):
        raise ValueError("Airline identifiers and names must be unique.")
    if len({route[0] for route in routes}) != len(routes):
        raise ValueError("Flight identifiers must be unique.")
    if len({(a, city.casefold()) for _, a, city, _, _ in routes}) != len(routes):
        raise ValueError("Airline and destination pairs must be unique.")
    if not airlines or not routes or any(not name or len(name) > 100 for _, name in airlines):
        raise ValueError("The catalogue must have valid airlines and routes.")
    if any(airline not in ids or not city or len(city) > 100 or not 0 <= seats <= 10000
           for _, airline, city, seats, _ in routes):
        raise ValueError("Every route must have a valid airline, destination and seat count.")
    return airlines, routes
