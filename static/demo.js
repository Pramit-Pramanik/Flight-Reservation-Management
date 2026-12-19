(() => {
  const filter = document.querySelector(".filters");
  const search = document.querySelector("#search");
  const airline = document.querySelector("#airline");
  const travelers = document.querySelector("#travelers");
  const budget = document.querySelector("#budget");
  const count = document.querySelector(".board .counter");
  const empty = document.querySelector("#preview-empty");
  const summary = document.querySelector("#preview-summary");
  const list = document.querySelector(".flight-list");
  const money = new Intl.NumberFormat("en-IN", {style:"currency", currency:"INR"});
  const airport = { Delhi: "DEL", Kolkata: "CCU", Bangalore: "BLR" };
  const key = "flight-desk.public-flights.v1";
  const initial = Array.from(list.children, row => ({
    id: row.dataset.id,
    destination: row.dataset.destination,
    airline: row.dataset.airline,
    seats: Number(row.dataset.seats),
    price: Number(row.dataset.price),
  }));

  function readFlights() {
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      if (Array.isArray(saved) && saved.length && saved.every(f =>
        typeof f?.id === "string" && typeof f.destination === "string" &&
        typeof f.airline === "string" && Number.isSafeInteger(f.seats) &&
        f.seats >= 0 && Number.isFinite(f.price) && f.price > 0)) return saved;
    } catch {}
    return initial;
  }

  function el(tag, name, value) {
    const node = document.createElement(tag);
    if (name) node.className = name;
    if (value !== undefined) node.textContent = value;
    return node;
  }

  function renderRow(flight, people, best) {
    const row = el("li", "flight-row" + (best ? " featured-row" : ""));
    const destination = el("div", "destination");
    if (Object.hasOwn(airport, flight.destination)) {
      const chip = el("span", "airport-code", airport[flight.destination]);
      chip.setAttribute("aria-hidden", "true");
      destination.append(chip);
    }
    const title = el("div");
    title.append(el("strong", "", flight.destination), el("small", "", flight.airline));
    destination.append(title);
    const seats = el("p", "availability", flight.seats + (flight.seats === 1 ? " seat left" : " seats left"));
    const amount = el("div", "amount");
    amount.append(el("strong", "", money.format(flight.total / 100)),
      el("small", "", people + " × " + money.format(flight.price) + " per seat"));
    const reasons = [!flight.enough && "Not enough seats", !flight.affordable && "Over budget"].filter(Boolean);
    const state = el("p", reasons.length ? "inactive" : "availability", reasons.join(" · ") || "Fits group");
    row.append(destination, seats, amount, state);
    return row;
  }

  function applyFilters() {
    if (!travelers.validity.valid || !budget.validity.valid) return;
    const people = Number(travelers.value);
    const limit = budget.value === "" ? Infinity : Math.round(Number(budget.value) * 100);
    const query = search.value.trim().toLocaleLowerCase("en-IN");
    const rows = readFlights().filter(flight =>
      (flight.destination.toLocaleLowerCase("en-IN").includes(query) ||
       flight.id.toLocaleLowerCase("en-IN").includes(query)) &&
      (!airline.value || flight.airline === airline.value)).map(flight => {
        const total = Math.round(flight.price * 100) * people;
        const enough = flight.seats >= people;
        const affordable = total <= limit;
        return {...flight, total, enough, affordable, fits: enough && affordable};
      }).sort((a, b) => Number(b.fits) - Number(a.fits) || a.total - b.total ||
        a.destination.localeCompare(b.destination) || a.id.localeCompare(b.id));
    const fits = rows.filter(flight => flight.fits);
    list.replaceChildren(...rows.map(flight => renderRow(flight, people, flight === fits[0])));
    count.textContent = rows.length + (rows.length === 1 ? " option" : " options");
    empty.hidden = rows.length !== 0;
    summary.hidden = rows.length === 0;
    summary.classList.toggle("no-fit", !fits.length);
    summary.replaceChildren(el("strong", "", fits.length
      ? fits.length + (fits.length === 1 ? " option fits your group" : " options fit your group")
      : "No option fits your group"));
    if (fits[0]) summary.append(el("span", "", "Lowest group fare: " +
      money.format(fits[0].total / 100) + " · " + fits[0].airline + " to " + fits[0].destination));
  }

  filter.addEventListener("submit", event => { event.preventDefault(); applyFilters(); });
  filter.addEventListener("input", applyFilters);
  document.querySelector("#clear-preview").addEventListener("click", () => {
    filter.reset();
    applyFilters();
    search.focus();
  });
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) applyFilters();
  });
  window.addEventListener("pageshow", applyFilters);
  applyFilters();
})();
