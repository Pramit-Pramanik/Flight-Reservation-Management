"""Import the bundled CSVs into the demo schema without resetting changed rows."""

from .repository import Repository, ReservationError, Settings


def main():
    try:
        airlines, routes = Repository(Settings.from_env()).seed()
    except (ReservationError, ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Validated {airlines} airlines and {routes} routes; existing rows were preserved.")


if __name__ == "__main__":
    main()
