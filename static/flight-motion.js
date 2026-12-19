(() => {
  const artwork = document.querySelector("#flight-artwork");
  const button = document.querySelector("#flight-motion");
  if (!artwork || !button) return;

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const play = button.querySelector("[data-play]");
  const pause = button.querySelector("[data-pause]");
  let paused = false;
  let svg;

  function render() {
    if (!svg) return;
    svg.classList.toggle("orbit-enabled", !reduced.matches);
    svg.classList.toggle("orbit-paused", paused);
    button.hidden = reduced.matches;
    play.toggleAttribute("hidden", !paused);
    pause.toggleAttribute("hidden", paused);
    const label = paused ? "Play flight animation" : "Pause flight animation";
    button.setAttribute("aria-label", label);
    button.title = label;
  }

  function attach() {
    const root = artwork.contentDocument?.documentElement;
    if (root?.localName !== "svg") return;
    svg = root;
    render();
  }

  artwork.addEventListener("load", attach);
  attach();
  button.addEventListener("click", () => {
    paused = !paused;
    render();
  });
  reduced.addEventListener("change", render);
})();
