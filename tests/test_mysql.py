from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import os
import uuid

import pytest

from flight_reservation.repository import Repository, ReservationError, Settings


pytestmark = pytest.mark.skipif(os.getenv("RUN_MYSQL_TESTS") != "1", reason="requires an isolated MySQL demo schema")


def test_real_mysql_seed_booking_ownership_and_concurrency():
    repo = Repository(Settings.from_env())
    assert repo.seed() == (3, 9)
    assert repo.seed() == (3, 9)
    assert len(repo.flights()) >= 9
    suffix = uuid.uuid4().hex[:8].upper()
    key = "T" + suffix
    owner1, owner2 = "test:" + suffix + "a", "test:" + suffix + "b"
    repo.add_flight(key, "A01", "Test city " + suffix, 1, "42.25")
    try:
        def reserve(owner):
            try:
                return owner, repo.book(owner, key, 1)
            except ReservationError:
                return owner, None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, [owner1, owner2]))
        [(owner, pnr)] = [(owner, pnr) for owner, pnr in results if pnr is not None]
        other = owner2 if owner == owner1 else owner1
        assert repo.flights(key)[0]["seats"] == 0
        assert repo.bookings(owner, pnr)[0]["total"] == Decimal("42.25")
        assert not repo.bookings(other, pnr)
        with pytest.raises(ReservationError):
            repo.cancel(other, pnr)
        repo.cancel(owner, pnr)
        assert not repo.bookings(owner, pnr)
        assert repo.flights(key)[0]["seats"] == 1
        with pytest.raises(ReservationError):
            repo.cancel(owner, pnr)
        assert repo.flights(key)[0]["seats"] == 1
    finally:
        for owner in (owner1, owner2):
            for row in repo.bookings(owner):
                repo.cancel(owner, row["pnr"])
        repo.delete_flight(key)
