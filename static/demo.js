const filter = document.querySelector(".filters");
const search = document.querySelector("#search");
const airline = document.querySelector("#airline");
const count = document.querySelector(".board .counter");
const empty = document.querySelector("#preview-empty");
const rows = Array.from(document.querySelectorAll(".flight-row"));

function applyFilters() {
  const query = search.value.trim().toLocaleLowerCase("en-IN");
  let shown = 0;
  for (const row of rows) {
    const show = row.dataset.destination.toLocaleLowerCase("en-IN").includes(query)
      && (!airline.value || row.dataset.airline === airline.value);
    row.hidden = !show;
    shown += Number(show);
  }
  count.textContent = `${shown} ${shown === 1 ? "route" : "routes"}`;
  empty.hidden = shown !== 0;
}

filter.addEventListener("submit", (event) => { event.preventDefault(); applyFilters(); });
filter.addEventListener("input", applyFilters);
document.querySelector("#clear-preview").addEventListener("click", () => {
  filter.reset();
  applyFilters();
  search.focus();
});
