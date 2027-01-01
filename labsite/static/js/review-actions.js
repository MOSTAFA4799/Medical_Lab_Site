// Review screen: an action that asks for changes needs a note, so focus the note box and stop an empty submit.
(function () {
  var form = document.querySelector("[data-review-form]");
  if (!form) return;
  var note = form.querySelector("[name=note]");
  form.addEventListener("click", function (e) {
    var btn = e.target.closest("button[data-needs-note]");
    if (btn && note && !note.value.trim()) {
      e.preventDefault();
      note.focus();
      note.classList.add("needs-note");
    }
  });
  if (note) note.addEventListener("input", function () { note.classList.remove("needs-note"); });
})();
