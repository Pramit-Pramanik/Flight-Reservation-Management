(() => {
  'use strict';
  const editsKey = 'flight-desk.public-flights.v1';
  const sessionKey = 'flight-desk.public-admin.demo.v1';
  const password = 'flightdesk-demo';
  const bookings = window.FlightDeskBookings;
  const byId = id => document.getElementById(id);
  const login = byId('preview-login');
  const gate = byId('preview-gate');
  const editor = byId('preview-editor');
  const lock = byId('preview-lock');
  const add = byId('preview-add');
  const list = byId('preview-flights');
  const rowTemplate = byId('flight-editor');
  const errorBox = byId('preview-error');
  const statusBox = byId('preview-status');
  const fare = new Intl.NumberFormat('en-IN', {style:'currency', currency:'INR'});
  let flights = [];
  let airlines = [];
  let original = [];
  let loading = false;

  function feedback(message = '', isError = false) {
    errorBox.textContent = isError ? message : '';
    statusBox.textContent = isError ? '' : message;
    errorBox.hidden = !isError || !message;
    statusBox.hidden = isError || !message;
  }

  function readRows(input) {
    const used = new Set();
    if (!Array.isArray(input)) throw new Error('The flight list is invalid.');
    return input.map(row => {
      if (!row || typeof row !== 'object' || !['string','number'].includes(typeof row.id)) throw new Error('A flight record is invalid.');
      const {id, destination, airline, seats, price} = row;
      const code = String(id);
      const indexed = code.toUpperCase();
      if (!/^[A-Za-z0-9][A-Za-z0-9-]{0,15}$/.test(code) || used.has(indexed) ||
          typeof destination !== 'string' || !destination.trim() || destination.length > 100 ||
          typeof airline !== 'string' || !airline.length ||
          !Number.isInteger(seats) || seats < 0 || seats > 10000 ||
          typeof price !== 'number' || !Number.isFinite(price) || price <= 0 || price > 9999999999.99) {
        throw new Error('A flight record is invalid.');
      }
      used.add(indexed);
      return {id, destination, airline, seats, price};
    });
  }

  function airlinesFor(select, selected = '') {
    select.replaceChildren(new Option('Choose airline', ''));
    for (const carrier of new Set([...airlines, ...(selected ? [selected] : [])])) {
      select.add(new Option(carrier, carrier));
    }
    select.value = selected;
  }

  function fields(form, allowed = airlines) {
    const data = new FormData(form);
    const destination = String(data.get('destination') || '').trim();
    const airline = String(data.get('airline') || '');
    const seatsText = String(data.get('seats') || '').trim();
    const priceText = String(data.get('price') || '').trim();
    if (!destination || destination.length > 100) throw new Error('Enter a destination of up to 100 characters.');
    if (!allowed.includes(airline)) throw new Error('Choose an airline from the list.');
    if (!/^[0-9]{1,5}$/.test(seatsText) || Number(seatsText) > 10000) throw new Error('Seats must be a whole number from 0 to 10,000.');
    if (!/^[0-9]{1,10}(?:\.[0-9]{1,2})?$/.test(priceText) || Number(priceText) <= 0 || Number(priceText) > 9999999999.99) {
      throw new Error('Enter a positive INR fare with at most two decimal places.');
    }
    return {destination, airline, seats:Number(seatsText), price:Number(priceText)};
  }

  function currentFlights() {
    const saved = localStorage.getItem(editsKey);
    return saved ? readRows(JSON.parse(saved)) : [...original];
  }

  function persist(next) {
    try { localStorage.setItem(editsKey, JSON.stringify(next)); }
    catch { throw new Error('Browser storage is unavailable. No flight changes were saved.'); }
    flights = next;
  }

  function rowFor(initial) {
    const fragment = rowTemplate.content.cloneNode(true);
    const details = fragment.querySelector('details');
    const form = fragment.querySelector('form');
    const [city, flight, availability] = fragment.querySelectorAll('summary > *');
    const id = String(initial.id);
    function describe(row) {
      city.textContent = row.destination;
      flight.textContent = row.airline + ' · ' + id;
      availability.textContent = row.seats + ' capacity · ' + fare.format(row.price);
    }
    describe(initial);
    airlinesFor(form.elements.namedItem('airline'), initial.airline);
    form.elements.namedItem('destination').value = initial.destination;
    form.elements.namedItem('seats').value = initial.seats;
    form.elements.namedItem('price').value = initial.price;
    form.addEventListener('submit', async event => {
      event.preventDefault();
      try {
        await bookings.runExclusive(() => {
          const latest = currentFlights();
          const previous = latest.find(record => String(record.id) === id);
          if (!previous) throw new Error('This sample flight is no longer in the catalog.');
          const update = {...previous, ...fields(form, [...airlines, previous.airline])};
          const held = bookings.occupied(bookings.read(), id);
          if (held && (update.destination !== previous.destination || update.airline !== previous.airline)) {
            throw new Error('Cancel the demo bookings before changing this itinerary.');
          }
          if (update.seats < held) {
            throw new Error('Seat capacity cannot be lower than the number of booked seats.');
          }
          persist(latest.map(record => String(record.id) === id ? update : record));
          describe(update);
        });
        feedback('Saved flight ' + id + ' in this browser.');
      } catch (error) {
        feedback(error.message, true);
      }
    });
    return details;
  }

  function paint() {
    list.replaceChildren(...flights.map(rowFor));
    if (!flights.length) {
      const empty = document.createElement('p');
      empty.textContent = 'No sample flights yet.';
      list.append(empty);
    }
  }

  async function unlock() {
    if (loading) return;
    loading = true;
    login.querySelector('button').disabled = true;
    feedback('Loading sample flights.');
    try {
      const response = await fetch('static/catalog.json');
      if (!response.ok) throw new Error('The sample catalog could not load.');
      const catalog = await response.json();
      original = readRows(catalog.flights);
      airlines = [...new Set([
        ...(Array.isArray(catalog.airlines) ? catalog.airlines.filter(value => typeof value === 'string' && value.trim()) : []),
        ...original.map(row => row.airline),
      ])];
      let warning = '';
      try {
        const saved = localStorage.getItem(editsKey);
        flights = saved ? readRows(JSON.parse(saved)) : [...original];
      } catch {
        flights = [...original];
        warning = 'Saved edits could not be read. The original sample catalog is shown.';
      }
      airlinesFor(add.elements.namedItem('airline'));
      paint();
      gate.hidden = true;
      editor.hidden = false;
      lock.hidden = false;
      try { sessionStorage.setItem(sessionKey, 'unlocked'); }
      catch { /* Browsing restrictions do not prevent this page from opening. */ }
      feedback(warning || 'Sample-flight editor unlocked.', Boolean(warning));
      if (!warning) add.elements.namedItem('id').focus();
    } catch {
      feedback('Could not load the sample catalog. Try unlocking the demo again.', true);
    } finally {
      login.querySelector('button').disabled = false;
      loading = false;
    }
  }

  login.addEventListener('submit', event => {
    event.preventDefault();
    const input = byId('preview-password');
    if (input.value !== password) {
      feedback('That does not match the example password shown here.', true);
      input.focus();
      return;
    }
    login.reset();
    void unlock();
  });

  lock.addEventListener('click', () => {
    try { sessionStorage.removeItem(sessionKey); } catch { /* Current page can still lock. */ }
    editor.hidden = true;
    lock.hidden = true;
    gate.hidden = false;
    byId('preview-password').focus();
    feedback('Demo locked. Your browser edits were kept.');
  });

  add.addEventListener('submit', async event => {
    event.preventDefault();
    try {
      const id = String(new FormData(add).get('id') || '').trim().toUpperCase();
      if (!/^[A-Z0-9][A-Z0-9-]{0,15}$/.test(id)) throw new Error('Enter a flight code of 1 to 16 letters, digits, or internal hyphens.');
      const row = {id, ...fields(add)};
      await bookings.runExclusive(() => {
        const latest = currentFlights();
        if (latest.some(f => String(f.id).toUpperCase() === id)) throw new Error('That flight code already exists.');
        persist([...latest, row]);
        paint();
      });
      add.reset();
      add.elements.namedItem('id').focus();
      feedback('Added flight ' + id + ' in this browser.');
    } catch (error) {
      feedback(error.message, true);
    }
  });

  byId('preview-reset').addEventListener('click', async () => {
    if (!window.confirm('Restore the original sample catalog and remove this browser’s edits?')) return;
    try {
      await bookings.runExclusive(() => {
        if (bookings.read().length) throw new Error('Cancel your demo bookings before resetting the catalog.');
        localStorage.removeItem(editsKey);
        flights = [...original];
        paint();
      });
      feedback('Original sample catalog restored.');
    } catch (error) {
      feedback(error.message, true);
    }
  });

  try {
    if (sessionStorage.getItem(sessionKey) === 'unlocked') void unlock();
  } catch { /* The initial form stays available if session storage is blocked. */ }
})();
