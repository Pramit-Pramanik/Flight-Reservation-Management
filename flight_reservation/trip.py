"""Group fare calculations for the local browser planner."""
from decimal import Decimal, InvalidOperation


def read_trip(args):
    raw_people = args.get("travelers", "1")
    raw_budget = args.get("budget", "").strip()
    try:
        people = int(raw_people)
        if not 1 <= people <= 9:
            raise ValueError
    except ValueError:
        return 1, None, "", "Enter 1 to 9 travelers."
    try:
        limit = Decimal(raw_budget) if raw_budget else None
        if limit is not None and (
            not limit.is_finite() or not 0 <= limit <= 99999999 or limit.as_tuple().exponent < -2
        ):
            raise ValueError
    except (InvalidOperation, ValueError):
        return people, None, "", "Enter a total budget between ₹0 and ₹99,999,999 with up to two decimals."
    return people, limit, format(limit, ".2f") if limit is not None else "", None


def compare_flights(flights, travelers, budget):
    """Keep all options visible, but sort feasible ones first."""
    options = []
    for flight in flights:
        total = flight["price"] * travelers
        enough = flight["seats"] >= travelers
        affordable = budget is None or total <= budget
        options.append(dict(flight, group_total=total, enough=enough,
                            affordable=affordable, fits=enough and affordable))
    return sorted(options, key=lambda row: (not row["fits"], row["group_total"], row["id"]))
