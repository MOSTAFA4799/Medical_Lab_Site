// Review queue: filter rows by status chip and by search text, without reloading the page.
(function () {
  var table = document.querySelector("[data-queue]");
  if (!table) return;
  var rows = Array.prototype.slice.call(table.querySelectorAll("tbody tr[data-status]"));
  var chips = Array.prototype.slice.call(document.querySelectorAll("[data-stage]"));
  var search = document.querySelector("[data-queue-search]");
  var empty = document.querySelector("[data-queue-empty]");
  var stage = "";

  function apply() {
    var q = (search && search.value || "").trim().toLowerCase();
    var shown = 0;
    rows.forEach(function (row) {
      var ok = (!stage || row.dataset.status === stage) && (!q || row.dataset.text.indexOf(q) !== -1);
      row.hidden = !ok;
      if (ok) shown += 1;
    });
    if (empty) empty.classList.toggle("hidden", shown > 0 || rows.length === 0);
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      stage = chip.dataset.stage;
      chips.forEach(function (c) { c.setAttribute("aria-pressed", c === chip ? "true" : "false"); });
      apply();
    });
  });
  if (search) search.addEventListener("input", apply);
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && search && document.activeElement !== search && !/input|textarea|select/i.test(document.activeElement.tagName)) {
      e.preventDefault();
      search.focus();
    }
  });
})();
