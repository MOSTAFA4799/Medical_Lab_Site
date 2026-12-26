// Asks before a button marked data-confirm submits its form (inline onclick is blocked by the CSP).
document.addEventListener("click", function (e) {
  var btn = e.target.closest("[data-confirm]");
  if (btn && !window.confirm(btn.dataset.confirm)) e.preventDefault();
});
