// Typing a new list name picks "New list", so nobody has to click the radio first.
document.querySelectorAll("[data-picks]").forEach((input) => {
  const radio = document.getElementById(input.dataset.picks);
  input.addEventListener("input", () => { radio.checked = true; });
  input.addEventListener("focus", () => { radio.checked = true; });
});
