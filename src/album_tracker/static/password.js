// Show / hide the password as it's typed. Only the display changes; what's sent is the same.
document.querySelectorAll("[data-reveal]").forEach((button) => {
  const input = document.getElementById(button.getAttribute("aria-controls"));
  const label = button.querySelector("[data-reveal-label]");

  const setShown = (shown) => {
    input.type = shown ? "text" : "password";
    button.setAttribute("aria-pressed", String(shown));
    label.textContent = shown ? "Hide" : "Show";
  };

  button.hidden = false;
  button.addEventListener("click", () => {
    setShown(input.type === "password");
    input.focus();
  });
  // Hide again before sending, so the browser never remembers it as plain text.
  input.form.addEventListener("submit", () => setShown(false));
});
