"""Backward-compatible entry point for the flight reservation terminal app."""

from flight_reservation.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
