// Plain language / Scientific toggle: shows or hides blocks marked by audience.
(function () {
  var buttons = document.querySelectorAll("[data-audience-btn]");
  if (!buttons.length) return;
  function set(mode) {
    document.querySelectorAll("[data-for]").forEach(function (b) {
      b.hidden = b.dataset.for !== "both" && b.dataset.for !== mode;
    });
    buttons.forEach(function (btn) { btn.setAttribute("aria-pressed", btn.dataset.audienceBtn === mode); });
    try { localStorage.setItem("audience", mode); } catch (e) {}
  }
  buttons.forEach(function (btn) { btn.addEventListener("click", function () { set(btn.dataset.audienceBtn); }); });
  set((function () { try { return localStorage.getItem("audience"); } catch (e) { return null; } })() || "general");
})();
