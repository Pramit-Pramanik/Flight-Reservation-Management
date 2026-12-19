"""MySQL queries and reservation transactions, separate from either interface."""

from contextlib import contextmanager
from dataclasses import dataclass
import os
import re
import secrets
import string

import mysql.connector
from werkzeug.security import check_password_hash, generate_password_hash

from .catalog import code, fare, load_catalog


class ReservationError(Exception):
    """A safe, user-facing failure."""


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    user: str
    password: str

    @classmethod
    def from_env(cls):
        try:
            port = int(os.getenv("FLIGHT_DB_PORT", "3306"))
            if not 0 < port <= 65535:
                raise ValueError
        except ValueError as exc:
            raise ReservationError("Set FLIGHT_DB_PORT to a valid port number.") from exc
        return cls(os.getenv("FLIGHT_DB_HOST", "127.0.0.1"), port,
                   os.getenv("FLIGHT_DB_USER", "flight_demo"), os.getenv("FLIGHT_DB_PASSWORD", ""))


class Repository:
    def __init__(self, settings):
        self.settings = settings

    @contextmanager
    def transaction(self):
        db = cursor = None
        try:
            db = mysql.connector.connect(**vars(self.settings), database="flight_reservation_demo",
                                         connection_timeout=4, autocommit=False)
            cursor = db.cursor(dictionary=True, buffered=True)
            yield cursor
            db.commit()
        except mysql.connector.IntegrityError as exc:
            if db is not None:
                db.rollback()
            raise ReservationError("That record already exists or is still linked to another record.") from exc
        except mysql.connector.Error as exc:
            if db is not None:
                db.rollback()
            raise ReservationError("The demo database could not complete that request.") from exc
        except BaseException:
            if db is not None:
                db.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            if db is not None:
                db.close()

    def seed(self):
        airlines, routes = load_catalog()
        with self.transaction() as db:
            db.executemany("INSERT INTO airline_data VALUES (%s,%s) ON DUPLICATE KEY UPDATE A_No=A_No", airlines)
            db.executemany("""INSERT INTO destination_data (D_No,A_No,Dest_Name,Total_Seats,Price)
                VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE D_No=D_No""", routes)
        return len(airlines), len(routes)

    def flights(self, q="", airline=""):
        q = q.strip()[:100]
        with self.transaction() as db:
            db.execute("""SELECT d.D_No AS id,d.Dest_Name AS destination,a.A_name AS airline,
                    d.Total_Seats AS seats,d.Price AS price
                FROM destination_data d JOIN airline_data a ON a.A_No=d.A_No
                WHERE (%s='' OR a.A_name=%s)
                  AND (%s='' OR LOCATE(%s,d.Dest_Name)>0 OR LOCATE(%s,d.D_No)>0)
                ORDER BY d.Dest_Name,d.Price,d.D_No""", (airline, airline, q, q, q))
            return db.fetchall()

    def list_airlines(self):
        with self.transaction() as db:
            db.execute("SELECT A_No AS code,A_name AS name FROM airline_data ORDER BY A_name")
            return db.fetchall()

    def airline_names(self):
        return [row["name"] for row in self.list_airlines()]

    def book(self, owner, flight_id, seats):
        if type(seats) is not int or not 1 <= seats <= 9:
            raise ReservationError("Reserve between 1 and 9 seats.")
        with self.transaction() as db:
            db.execute("""SELECT d.Dest_Name AS destination,a.A_name AS airline,d.Price AS price
                FROM destination_data d JOIN airline_data a ON a.A_No=d.A_No
                WHERE d.D_No=%s FOR UPDATE""", (flight_id,))
            route = db.fetchone()
            if route is None:
                raise ReservationError("That route is no longer available.")
            db.execute("""UPDATE destination_data SET Total_Seats=Total_Seats-%s
                WHERE D_No=%s AND Total_Seats>=%s""", (seats, flight_id, seats))
            if db.rowcount != 1:
                raise ReservationError("There are not enough seats on that demo route.")
            pnr = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(10))
            db.execute("""INSERT INTO user_booking (PNR,Username,D_No,Destination,Airline,Seats,Total_Cost)
                VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (pnr, owner, flight_id, route["destination"], route["airline"], seats, route["price"] * seats))
        return pnr

    def bookings(self, owner, pnr=None):
        pnr = (pnr or "").strip().upper()
        with self.transaction() as db:
            db.execute("""SELECT PNR AS pnr,Destination AS destination,Airline AS airline,
                    Seats AS seats,Total_Cost AS total FROM user_booking
                WHERE Username=%s AND (%s='' OR PNR=%s)
                ORDER BY created_at DESC,PNR""", (owner, pnr, pnr))
            return db.fetchall()

    def cancel(self, owner, pnr):
        pnr = pnr.strip().upper()
        with self.transaction() as db:
            db.execute("SELECT D_No,Seats FROM user_booking WHERE PNR=%s AND Username=%s FOR UPDATE", (pnr, owner))
            booking = db.fetchone()
            if booking is None:
                raise ReservationError("No matching reservation in this account or browser session.")
            db.execute("UPDATE destination_data SET Total_Seats=Total_Seats+%s WHERE D_No=%s",
                       (booking["Seats"], booking["D_No"]))
            db.execute("DELETE FROM user_booking WHERE PNR=%s AND Username=%s", (pnr, owner))

    def register(self, user, password):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", user) or not 10 <= len(password) <= 128:
            raise ReservationError("Use a username of 3–40 letters, digits, dots, dashes or underscores and a password of 10–128 characters.")
        with self.transaction() as db:
            db.execute("INSERT INTO users VALUES (%s,%s)", (user, generate_password_hash(password)))

    def authenticate(self, user, password):
        with self.transaction() as db:
            db.execute("SELECT Password_hash FROM users WHERE Username=%s", (user,))
            row = db.fetchone()
        return bool(row and len(password) <= 128 and check_password_hash(row["Password_hash"], password))

    def _modify(self, sql, values):
        with self.transaction() as db:
            db.execute(sql, values)
            return db.rowcount

    def add_airline(self, airline, name):
        if not name or len(name) > 100:
            raise ValueError("Enter an airline name of up to 100 characters.")
        self._modify("INSERT INTO airline_data VALUES (%s,%s)", (code(airline, 12), name))

    def delete_airline(self, airline):
        if not self._modify("DELETE FROM airline_data WHERE A_No=%s", (code(airline, 12),)):
            raise ReservationError("Airline not found.")

    def add_flight(self, flight_id, airline, destination, seats, price):
        if not destination or len(destination) > 100 or not 0 <= seats <= 10000:
            raise ValueError("Enter a destination name and 0–10,000 seats.")
        self._modify("INSERT INTO destination_data (D_No,A_No,Dest_Name,Total_Seats,Price) VALUES (%s,%s,%s,%s,%s)",
                     (code(flight_id), code(airline, 12), destination, seats, fare(price)))

    def delete_flight(self, flight_id):
        if not self._modify("DELETE FROM destination_data WHERE D_No=%s", (code(flight_id),)):
            raise ReservationError("Route not found.")

    def set_price(self, flight_id, price):
        self._modify("UPDATE destination_data SET Price=%s WHERE D_No=%s", (fare(price), code(flight_id)))


    def admin_flights(self):
        with self.transaction() as db:
            db.execute("""SELECT d.D_No AS id,d.Dest_Name AS destination,d.A_No AS airline_code,
                    a.A_name AS airline,d.Total_Seats AS seats,d.Price AS price
                FROM destination_data d JOIN airline_data a ON a.A_No=d.A_No
                ORDER BY d.Dest_Name,d.Price,d.D_No""")
            return db.fetchall()

    def update_flight(self, flight_id, airline, destination, seats, price, original_seats):
        flight_id, airline = code(flight_id), code(airline, 12)
        destination = destination.strip()
        price = fare(price)
        if not destination or len(destination) > 100 or not 0 <= seats <= 10000:
            raise ValueError("Enter a destination name and 0-10,000 seats.")
        with self.transaction() as db:
            db.execute("SELECT A_No,Dest_Name,Total_Seats FROM destination_data WHERE D_No=%s FOR UPDATE", (flight_id,))
            prior = db.fetchone()
            if prior is None:
                raise ReservationError("Flight not found.")
            if prior["Total_Seats"] != original_seats:
                raise ReservationError("Seat availability changed while you were editing. Review the latest count and try again.")
            if (prior["A_No"], prior["Dest_Name"]) != (airline, destination):
                db.execute("SELECT PNR FROM user_booking WHERE D_No=%s LIMIT 1", (flight_id,))
                if db.fetchone():
                    raise ReservationError("Cancel or honor existing reservations before changing this itinerary.")
            db.execute("""UPDATE destination_data SET A_No=%s,Dest_Name=%s,Total_Seats=%s,Price=%s
                WHERE D_No=%s""", (airline, destination, seats, price, flight_id))
