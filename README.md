# Flight Desk

A flight reservation demo built on the original Flight Reservation Management project. The browser and terminal interfaces share the same Python reservation logic and MySQL database.

- **[Open the public preview](https://pramit-pramanik.github.io/Flight-Reservation-Management/)** to compare sample group fares, book or cancel demo seats, and explore the [public admin demo](https://pramit-pramanik.github.io/Flight-Reservation-Management/admin.html). Enter the public demo password `flightdesk-demo` to try editing sample inventory in your browser.
- **Run locally** to compare the total fare for 1–9 travelers against a group budget, then reserve or cancel sample seats.
- Read the [audit and verification report](AUDIT.md) for the refactor, testing, and hosting limits.

The original CSVs contain three airlines and nine destination/airline records. These are sample routes, fares, and seat counts, not schedules, current availability, or ticket offers. Kolkata (CCU), Delhi (DEL), and Bengaluru (BLR; “Bangalore” in the original data) use published airport codes. No passenger records ship with the project.

## Real-flight search

[Live flight search](https://pramit-pramanik.github.io/Flight-Reservation-Management/live.html) sends the airports, dates, and adult count you enter to KAYAK India. Search results and current offers are on KAYAK; booking, payment, and ticket servicing are with the airline or travel agency you choose. Flight Desk does not fetch or quote live fares, issue tickets, or operate an affiliate arrangement. The separate booking simulator continues to use its sample catalog.

## Run the full demo locally

Use Python 3.11+ and MySQL 8.4. From the repository folder:

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Open the MySQL client as a database administrator (`mysql -u root -p`, with the right port if yours differs). From the repository folder, run:

```sql
SOURCE schema.sql;
CREATE USER 'flight_demo'@'localhost' IDENTIFIED BY 'replace-with-your-own-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON flight_reservation_demo.* TO 'flight_demo'@'localhost';
```

Choose your own password; the example is not a default credential. If the user already exists, use its existing password instead of recreating it. The schema and catalog load are safe to run again; seeding does not reset sold seats or overwrite edited routes.

In the same shell where you will run the app, set the password you chose. The default connection is `127.0.0.1:3306` as `flight_demo`; override it with `FLIGHT_DB_HOST`, `FLIGHT_DB_PORT` or `FLIGHT_DB_USER` if needed.

```powershell
$env:FLIGHT_DB_PASSWORD = 'your-local-database-password'
# On macOS/Linux use: export FLIGHT_DB_PASSWORD='your-local-database-password'
python -m flight_reservation.seed
python -m flask --app flight_reservation.web:create_app run --host 127.0.0.1 --port 5088
```

Open [localhost:5088](http://localhost:5088/). Try Delhi for four travelers with a ₹15,000 total budget. The sample ₹12,000 option fits; the app explains why the other options do not. In another configured shell, `python final.py` opens the terminal interface, including account registration, sign-in, and reservations. The optional terminal admin menu requires a distinct `FLIGHT_ADMIN_PASSWORD` you set. The web demo uses an isolated browser session rather than the terminal accounts. If you want browser sessions to survive a Flask restart, set a random, private `FLIGHT_SECRET_KEY` in the environment.

## Manage demo flights locally

From the project folder, run `python -m flight_reservation.admin` in the activated virtual environment (Windows alternative: `.venv\Scripts\python.exe -m flight_reservation.admin`). Choose and confirm a 12–128 character admin password in the terminal, then open [Flight admin](http://localhost:5088/admin/). Re-run the same command to change the password. It is stored as a hash in the ignored local folder, never in Git. The public demo has its own openly shared access code and a separate browser-only inventory. It cannot sign into this local admin page or modify MySQL.

The admin page can add sample flights for existing airlines, or edit a flight's airline, destination, available seats and fare. An itinerary cannot change while reservations still reference it, and a seat count that changed while an admin was editing must be reviewed before saving. Prices in existing reservations are not recalculated.

## Project map

| Where | What it does |
| --- | --- |
| `flight_reservation/catalog.py`, `*_Data.csv` | Validate and preserve the original airline and route IDs; supply sample data. |
| `schema.sql`, `flight_reservation/seed.py` | Create the demo tables and load the catalog into MySQL. |
| `flight_reservation/repository.py` | Handles queries, accounts, and transactional booking and cancellation. |
| `final.py`, `flight_reservation/cli.py` | Provide the original terminal entry point and workflows. |
| `flight_reservation/web.py`, `templates/`, `static/` | Render the Flask interface using Jinja and plain CSS. |
| `flight_reservation/export_preview.py` | Exports the public browser-only flight demo without a database connection. |
| `tests/` | Cover validation, the web flow, MySQL transactions, and public export. |

Run the test suite with `python -m pip install -r requirements-dev.txt` and `python -m pytest -q`. To include the integration test, configure a **disposable seeded demo database**, then set `RUN_MYSQL_TESTS=1` in the environment before running pytest.

Generate a standalone Pages preview with `python -m flight_reservation.export_preview .local/public-preview`. GitHub Pages serves only that static output. Demo reservations and inventory changes are saved only in the visitor’s browser. They are not real tickets, do not collect payments, and do not use Flask or MySQL. Cancel demo bookings before resetting your browser’s catalog.

### Reference and design credits

Airport codes: [Airports Authority of India: Kolkata](https://www.aai.aero/sites/default/files/NM_CCU_Jun24_RevC_Final_Submission%20signed.pdf#page=7), [Delhi Airport](https://www.delhiairport.com/faqs.php), [Bengaluru Airport](https://pinnacle.bengaluruairport.com/). The browser layout uses an original illustration and a departure-board structure, with inspiration from [this flight dashboard](https://dribbble.com/shots/27244598-Flight-Booking-Dashboard-Departure-Seating-UI) and a [warm paper, sage, and rust palette](https://coolors.co/172d36-f4f1e8-e1eae5-a8412f-ffffff).
