(() => {
  const form = document.querySelector("#live-search");
  const from = document.querySelector("#live-origin");
  const to = document.querySelector("#live-destination");
  const depart = document.querySelector("#live-outbound");
  const inbound = document.querySelector("#live-return");
  const adults = document.querySelector("#live-adults");
  const dateISO = now => [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0")].join("-");
  const limit = () => {
    depart.min = dateISO(new Date());
    inbound.min = depart.value || depart.min;
  };
  function validate() {
    limit();
    const sameAirport = from.value && to.value && from.value.toUpperCase() === to.value.toUpperCase();
    to.setCustomValidity(sameAirport ? "Choose a different arrival airport." : "");
    inbound.setCustomValidity(inbound.value && depart.value && inbound.value < depart.value
      ? "The return date must be on or after departure." : "");
  }
  form.addEventListener("input", validate);
  form.addEventListener("submit", event => {
    event.preventDefault();
    validate();
    if (!form.reportValidity()) return;
    const route = from.value.toUpperCase() + "-" + to.value.toUpperCase();
    const segments = [route, depart.value, inbound.value, Number(adults.value) + "adults"].filter(Boolean);
    window.location.assign("https://www.kayak.co.in/flights/" + segments.join("/") + "?sort=bestflight_a");
  });
  validate();
  form.querySelector("button").disabled = false;
})();
