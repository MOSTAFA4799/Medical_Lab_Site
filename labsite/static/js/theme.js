// Light / dark theme. Loaded in <head> (no defer) so the saved choice is applied before first paint.
// With no saved choice the site follows the visitor's system setting.
(function () {
  var root = document.documentElement;
  var KEY = "theme";
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function systemDark() { return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches; }
  function effective() { var s = saved(); return s === "light" || s === "dark" ? s : (systemDark() ? "dark" : "light"); }
  function apply(mode) {
    root.setAttribute("data-theme", mode);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", mode === "dark" ? "#08202B" : "#0A6C74");
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.setAttribute("aria-pressed", mode === "dark");
      btn.setAttribute("aria-label", mode === "dark" ? btn.dataset.labelLight : btn.dataset.labelDark);
    });
  }
  root.setAttribute("data-theme", effective());
  document.addEventListener("DOMContentLoaded", function () {
    apply(effective());
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = effective() === "dark" ? "light" : "dark";
        try { localStorage.setItem(KEY, next); } catch (e) {}
        apply(next);
      });
    });
    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
        if (!saved()) apply(effective());
      });
    }
  });
})();
