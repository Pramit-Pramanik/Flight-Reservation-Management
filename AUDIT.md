# Flight Desk audit report

## What was fixed

| Priority | Finding in the original project | Outcome |
| --- | --- | --- |
| High | The terminal code contained embedded credentials and used a local serialized account file. | Runtime credentials now come from the environment. New account passwords are hashed using Werkzeug. Legacy account files and old database data are not loaded or migrated. |
| High | Reserving and canceling seats used separate writes and did not consistently tie cancellation to the reservation owner. | The repository scopes reservation reads and cancels to the owner. MySQL updates the seat count and reservation together in one transaction; a repeated cancellation cannot restore seats twice. |
| High | The terminal's numeric conversion and file assumptions did not match the existing text IDs or a normal local checkout. | The catalog validates and preserves IDs like `A01` and `D1`, resolves files from the project, and validates references, capacity, and fares before import. |
| Medium | Business logic, SQL, and user prompts were interleaved in one large file. | Terminal, Flask, and export are small interfaces on top of a shared catalog and repository. The original `python final.py` entry point still works. |
| Medium | There was no public/private boundary for a website. | The published demo uses the sample catalog and stores simulated reservations and inventory edits only in the visitor’s browser. It does not expose the database, accounts, or mutation endpoints. Local browser writes require session ownership and a CSRF token. |

## Verification

- 13 automated tests passed with MySQL 8.4, including two concurrent requests for the last seat, stock restoration, duplicate cancellation, session ownership, CSRF rejection, CSV validation, and static export.
- On the laptop, the browser loaded all nine rows, filtered them by destination and airline, reserved two seats, kept the confirmation after reload, and restored seats after cancellation. The 390px layout had no horizontal overflow.
- The seed was run again against the isolated demo database and preserved existing records. No existing reservation database or passenger information was imported.

## Remaining limits

- This is a portfolio app, not an airline integration. The sample fares and seat counts are not live data. Public deployment of the transactional app would need authenticated accounts, rate limits, operational monitoring, a private database, and a retention policy.
- The local browser identifies an anonymous session, not a real passenger. Losing that session can remove access to its sample bookings.
- Earlier Git history was preserved. If an old committed credential was ever used outside a disposable demo, rotate it and check its use; deleting it from the current files is not a rotation.
