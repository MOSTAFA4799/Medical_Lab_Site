// Sets progress bar widths from data-width (inline style attributes are blocked by the CSP).
document.querySelectorAll(".progress-fill[data-width]").forEach(function (el) {
  el.style.width = el.dataset.width + "%";
});
