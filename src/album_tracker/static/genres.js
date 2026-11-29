// When the genre tabs don't fit on one row, scroll them sideways rather than stack them,
// so the chosen tab still stands on the list's rule. Without this script they wrap.
const crate = document.querySelector(".crate");
if (crate) {
  const strip = crate.querySelector(".crate-tabs");
  const steps = crate.querySelector(".crate-steps");
  const [back, forward] = steps.querySelectorAll("button");

  const showEdges = () => {
    const end = strip.scrollWidth - strip.clientWidth;
    crate.classList.toggle("at-start", strip.scrollLeft <= 1);
    crate.classList.toggle("at-end", strip.scrollLeft >= end - 1);
    back.disabled = strip.scrollLeft <= 1;
    forward.disabled = strip.scrollLeft >= end - 1;
  };

  const fit = () => {
    crate.classList.remove("is-overflowing");
    steps.hidden = true;
    const first = strip.firstElementChild, last = strip.lastElementChild;
    const bottom = (tab) => tab.offsetTop + tab.offsetHeight;
    if (bottom(last) - bottom(first) > 2) {  // the last tab wrapped onto a lower row
      crate.classList.add("is-overflowing");
      steps.hidden = false;
      strip.style.setProperty("--pin", `${first.offsetWidth + parseFloat(getComputedStyle(strip).columnGap)}px`);
    }
    showEdges();
  };

  fit();
  const chosen = strip.querySelector('[aria-current="page"]');
  if (chosen && crate.classList.contains("is-overflowing")) {
    // Centre the chosen tab in the room left of the pinned "All genres" tab, so neither fade clips it.
    const pin = parseFloat(strip.style.getPropertyValue("--pin"));
    const tab = chosen.parentElement;
    const room = strip.clientWidth - pin;
    strip.scrollLeft = tab.offsetLeft - pin - Math.max(0, (room - tab.offsetWidth) / 2);
  }
  showEdges();

  strip.addEventListener("scroll", showEdges, { passive: true });
  let width = crate.clientWidth;
  new ResizeObserver(() => {  // only a change of width can change the fit
    if (crate.clientWidth !== width) { width = crate.clientWidth; fit(); }
  }).observe(crate);
  steps.addEventListener("click", (event) => {
    const step = event.target.closest("[data-step]");
    if (!step) return;
    const smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    strip.scrollBy({ left: step.dataset.step * strip.clientWidth * 0.7, behavior: smooth ? "smooth" : "auto" });
  });
}
