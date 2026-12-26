// Reference range strip: positions are set here (not inline styles) so the CSP can stay strict.
(function () {
  document.querySelectorAll("[data-range]").forEach(function (el) {
    var min = +el.dataset.min, max = +el.dataset.max, lo = +el.dataset.lo, hi = +el.dataset.hi;
    var input = el.querySelector("input[type=range]");
    var normal = el.querySelector(".range-normal");
    var marker = el.querySelector(".range-marker");
    var out = el.querySelector("[data-readout]");
    var pct = function (v) { return ((v - min) / (max - min)) * 100; };
    normal.style.insetInlineStart = pct(lo) + "%";
    normal.style.width = (pct(hi) - pct(lo)) + "%";
    function update() {
      var v = +input.value;
      marker.style.insetInlineStart = pct(v) + "%";
      var state = v < lo ? el.dataset.low : v > hi ? el.dataset.high : el.dataset.ok;
      out.textContent = v + " " + el.dataset.unit + " · " + state;
      out.classList.toggle("text-danger", v < lo || v > hi);
    }
    input.min = min; input.max = max; input.step = el.dataset.step || 0.1;
    input.addEventListener("input", update);
    input.value = el.dataset.start; update();
  });
})();
