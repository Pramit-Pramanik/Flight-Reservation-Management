"""Terminal interface for the Python/MySQL demo."""

import os
from getpass import getpass
from hmac import compare_digest

from .repository import Repository, ReservationError, Settings


def prompt(label):
    return input(f"{label}: ").strip()


def table(rows, columns):
    if not rows:
        print("No results.")
        return
    print(" | ".join(columns))
    for row in rows:
        print(" | ".join(str(row.get(key, "")) for key in columns))


def passenger(repo, owner):
    while True:
        print("\n1 List/search  2 Book  3 My bookings  4 Cancel  0 Sign out")
        try:
            match prompt("Choice"):
                case "0":
                    return
                case "1":
                    table(repo.flights(prompt("Destination (optional)"), prompt("Airline (optional)")),
                          ("id", "destination", "airline", "seats", "price"))
                case "2":
                    pnr = repo.book(owner, prompt("Flight ID"), int(prompt("Seats")))
                    print(f"Demo reservation saved. PNR: {pnr}")
                case "3":
                    table(repo.bookings(owner, prompt("PNR (blank for all)") or None),
                          ("pnr", "destination", "airline", "seats", "total"))
                case "4":
                    pnr = prompt("PNR")
                    if pnr and prompt(f"Cancel {pnr}? Type yes") == "yes":
                        repo.cancel(owner, pnr)
                        print("Demo reservation cancelled.")
                case _:
                    print("Unknown choice.")
        except (ReservationError, ValueError) as exc:
            print(exc)


def admin(repo):
    expected = os.getenv("FLIGHT_ADMIN_PASSWORD")
    if not expected or not compare_digest(getpass("Admin password: ").encode(), expected.encode()):
        print("Admin access unavailable or password incorrect.")
        return
    while True:
        print("\n1 Airlines  2 Add airline  3 Delete airline  4 Flights")
        print("5 Add flight  6 Set price  7 Delete flight  0 Sign out")
        try:
            match prompt("Choice"):
                case "0":
                    return
                case "1":
                    table(repo.list_airlines(), ("code", "name"))
                case "2":
                    repo.add_airline(prompt("Airline code"), prompt("Name"))
                case "3":
                    key = prompt("Airline code")
                    if key and prompt(f"Delete airline {key}? Type yes") == "yes":
                        repo.delete_airline(key)
                case "4":
                    table(repo.flights(), ("id", "destination", "airline", "seats", "price"))
                case "5":
                    repo.add_flight(prompt("Flight ID"), prompt("Airline code"), prompt("Destination"),
                                    int(prompt("Seats")), prompt("Demo fare in INR"))
                case "6":
                    repo.set_price(prompt("Flight ID"), prompt("Demo fare in INR"))
                case "7":
                    key = prompt("Flight ID")
                    if key and prompt(f"Delete flight {key}? Type yes") == "yes":
                        repo.delete_flight(key)
                case _:
                    print("Unknown choice.")
        except (ReservationError, ValueError) as exc:
            print(exc)


def main():
    try:
        repo = Repository(Settings.from_env())
        print("Flight Reservation Management | demo only; no live flights or purchases")
        while True:
            print("\n1 Register  2 Sign in  3 Administrator  0 Exit")
            try:
                match prompt("Choice"):
                    case "0":
                        return 0
                    case "1":
                        user = prompt("Username")
                        password = getpass("Password: ")
                        if password == getpass("Confirm password: "):
                            repo.register(user, password)
                            print("Demo account created.")
                        else:
                            print("Passwords do not match.")
                    case "2":
                        user = prompt("Username")
                        if repo.authenticate(user, getpass("Password: ")):
                            passenger(repo, user)
                        else:
                            print("Invalid username or password.")
                    case "3":
                        admin(repo)
                    case _:
                        print("Unknown choice.")
            except ReservationError as exc:
                print(exc)
    except (KeyboardInterrupt, EOFError):
        print()
        return 0
    except ReservationError as exc:
        print(exc)
        return 1
