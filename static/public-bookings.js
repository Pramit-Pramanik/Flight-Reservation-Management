// Static demo only: changes stay in this browser. No requests are sent.
(() => {
  const key = "flight-desk.public-bookings.v1";
  function read() {
    const records = JSON.parse(localStorage.getItem(key) || "[]");
    if (!Array.isArray(records) || !records.every(item =>
      typeof item?.reference === "string" && typeof item.flightId === "string" &&
      typeof item.destination === "string" && typeof item.airline === "string" &&
      Number.isSafeInteger(item.seats) && item.seats >= 1 && item.seats <= 9 &&
      Number.isSafeInteger(item.total) && item.total > 0)) {
      throw new Error("Your saved demo bookings could not be read.");
    }
    return records;
  }
  const occupied = (records, id) => records.reduce((total, item) =>
    total + (item.flightId === id ? item.seats : 0), 0);
  function reserve(flight, seats, expectedPrice, maxTotal) {
    if (!Number.isSafeInteger(seats) || seats < 1 || seats > 9) {
      throw new Error("Choose between 1 and 9 travelers.");
    }
    if (!flight) throw new Error("That sample flight is no longer available.");
    const price = Math.round(flight.price * 100);
    const total = price * seats;
    if (price !== expectedPrice || total > maxTotal) {
      throw new Error("The fare changed. Review the current price before booking.");
    }
    const records = read();
    if (flight.seats - occupied(records, flight.id) < seats) {
      throw new Error("That flight no longer has enough sample seats.");
    }
    let reference;
    do {
      reference = "DEMO-" + crypto.randomUUID().replace(/-/g, "").slice(0, 8).toUpperCase();
    } while (records.some(item => item.reference === reference));
    const booking = {reference, flightId: flight.id, destination: flight.destination,
      airline: flight.airline, seats, total};
    localStorage.setItem(key, JSON.stringify([booking, ...records]));
    return booking;
  }
  function cancel(reference) {
    const records = read();
    const remaining = records.filter(item => item.reference !== reference);
    if (remaining.length === records.length) throw new Error("That demo booking is already gone.");
    localStorage.setItem(key, JSON.stringify(remaining));
  }
  async function runExclusive(action) {
    return navigator.locks ? navigator.locks.request(key, action) : action();
  }
  window.FlightDeskBookings = {key, read, occupied, reserve, cancel, runExclusive};
})();
