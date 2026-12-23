(function () {
  const lightbox = document.getElementById("lightbox");
  const lightboxImg = lightbox.querySelector("img");
  const lightboxCaption = lightbox.querySelector(".lightbox-caption");
  const buttons = Array.from(document.querySelectorAll(".photo-open"));
  let index = 0;

  function show(i) {
    if (!buttons.length) return;
    index = (i + buttons.length) % buttons.length;
    const btn = buttons[index];
    lightboxImg.src = btn.dataset.full;
    lightboxImg.alt = btn.dataset.caption || btn.querySelector("img").alt || "";
    lightboxCaption.textContent = btn.dataset.caption || "";
    lightbox.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function hide() {
    lightbox.hidden = true;
    document.body.style.overflow = "";
    lightboxImg.removeAttribute("src");
  }

  buttons.forEach((btn, i) => {
    btn.addEventListener("click", () => show(i));
  });
  lightbox.querySelector(".lightbox-close").addEventListener("click", hide);
  lightbox.querySelector(".lightbox-prev").addEventListener("click", () => show(index - 1));
  lightbox.querySelector(".lightbox-next").addEventListener("click", () => show(index + 1));
  lightbox.addEventListener("click", (event) => {
    if (event.target === lightbox) hide();
  });
  document.addEventListener("keydown", (event) => {
    if (lightbox.hidden) return;
    if (event.key === "Escape") hide();
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
  });

  const mapEl = document.getElementById("route-map");
  if (!mapEl || typeof L === "undefined") return;

  fetch("data/public.json")
    .then((res) => res.json())
    .then((data) => {
      const points = data.route || [];
      const map = L.map(mapEl, { scrollWheelZoom: false });
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      }).addTo(map);

      if (!points.length) {
        map.setView([10, 160], 3);
        return;
      }

      const latlngs = [];
      points.forEach((point, i) => {
        let lon = point.lon;
        // Keep the Los Angeles → Auckland leg crossing the Pacific, not the Atlantic.
        if (i > 0 && points[i - 1].lon < -100 && lon > 100) {
          lon -= 360;
        }
        const latlng = [point.lat, lon];
        latlngs.push(latlng);
        L.circleMarker(latlng, {
          radius: 8,
          color: "#8c3b1d",
          fillColor: "#b8502a",
          fillOpacity: 0.95,
          weight: 2,
        })
          .addTo(map)
          .bindPopup(
            "<strong>" +
              (point.label || "Stop") +
              "</strong><br>" +
              (point.date || "") +
              (point.time ? " · " + point.time : "")
          );
      });

      if (latlngs.length > 1) {
        L.polyline(latlngs, { color: "#1d4f4a", weight: 3, opacity: 0.85 }).addTo(map);
      }
      map.fitBounds(latlngs, { padding: [28, 28], maxZoom: 5 });
    })
    .catch(() => {
      mapEl.innerHTML = "<p style='padding:16px'>The route map could not be loaded.</p>";
    });
})();
