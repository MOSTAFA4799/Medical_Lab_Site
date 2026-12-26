// Starts the Cloudinary player on every <video class="cou-video"> (private, signed URLs).
(function () {
  function start(el) {
    var cloudName = el.dataset.cloudName, url = el.dataset.videoUrl;
    if (!cloudName || !url || typeof cloudinary === "undefined" || el.dataset.ready) return;
    el.dataset.ready = "1";
    var id = (el.id || "cou-video") + "-" + Math.random().toString(36).slice(2, 11);
    el.id = id;
    var player = cloudinary.videoPlayer(id, {
      cloudName: cloudName, fluid: true,
      colors: { base: el.dataset.baseColor || "#0A6C74", accent: "#4FD1C5", text: "#fff" }
    });
    player.source(url);
  }
  function all() { document.querySelectorAll("video.cou-video").forEach(start); }
  document.addEventListener("DOMContentLoaded", all);
  document.addEventListener("htmx:afterSettle", all);
})();
