/* Trip log: photo lightbox + day navigation highlighting */
(function () {
  "use strict";
  var links = Array.prototype.slice.call(document.querySelectorAll("a[data-lb]"));
  var lb = document.getElementById("lightbox");
  if (lb && links.length) {
    var img = lb.querySelector(".lb-stage img");
    var cap = lb.querySelector(".lb-cap");
    var count = lb.querySelector(".lb-count");
    var idx = 0, lastFocus = null, touchX = null;

    function show(i) {
      idx = (i + links.length) % links.length;
      var a = links[idx];
      img.src = a.getAttribute("href");
      img.alt = a.getAttribute("data-caption") || "";
      cap.textContent = a.getAttribute("data-caption") || "";
      count.textContent = (idx + 1) + " / " + links.length;
      // preload neighbours
      [idx + 1, idx - 1].forEach(function (j) {
        var p = new Image();
        p.src = links[(j + links.length) % links.length].getAttribute("href");
      });
    }
    function open(i) {
      lastFocus = document.activeElement;
      show(i);
      lb.classList.add("open");
      lb.setAttribute("aria-hidden", "false");
      document.body.classList.add("lb-lock");
      lb.querySelector(".lb-close").focus();
      if (history.pushState) history.pushState({ lb: true }, "");
    }
    function close(fromPop) {
      if (!lb.classList.contains("open")) return;
      lb.classList.remove("open");
      lb.setAttribute("aria-hidden", "true");
      document.body.classList.remove("lb-lock");
      img.removeAttribute("src");
      if (lastFocus && lastFocus.focus) lastFocus.focus();
      if (!fromPop && history.state && history.state.lb) history.back();
    }
    links.forEach(function (a, i) {
      a.addEventListener("click", function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;
        e.preventDefault();
        open(i);
      });
    });
    lb.querySelector(".lb-close").addEventListener("click", function () { close(); });
    lb.querySelector(".lb-prev").addEventListener("click", function () { show(idx - 1); });
    lb.querySelector(".lb-next").addEventListener("click", function () { show(idx + 1); });
    lb.addEventListener("click", function (e) { if (e.target === lb || e.target.classList.contains("lb-stage")) close(); });
    document.addEventListener("keydown", function (e) {
      if (!lb.classList.contains("open")) return;
      if (e.key === "Escape") close();
      else if (e.key === "ArrowRight") show(idx + 1);
      else if (e.key === "ArrowLeft") show(idx - 1);
      else if (e.key === "Tab") {
        var f = Array.prototype.slice.call(lb.querySelectorAll("button"));
        var k = f.indexOf(document.activeElement);
        e.preventDefault();
        f[(k + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus();
      }
    });
    var stage = lb.querySelector(".lb-stage");
    stage.addEventListener("touchstart", function (e) { touchX = e.changedTouches[0].clientX; }, { passive: true });
    stage.addEventListener("touchend", function (e) {
      if (touchX === null) return;
      var dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 45) show(idx + (dx < 0 ? 1 : -1));
      touchX = null;
    }, { passive: true });
    window.addEventListener("popstate", function () { close(true); });
  }

  // Highlight the day currently in view in the top navigation
  var navLinks = Array.prototype.slice.call(document.querySelectorAll(".daynav a[href^='#day-']"));
  var days = navLinks.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  function onScroll() {
    var y = window.scrollY + 120, active = -1;
    days.forEach(function (d, i) { if (d && d.offsetTop <= y) active = i; });
    navLinks.forEach(function (a, i) { a.classList.toggle("active", i === active); });
    var top = document.querySelector(".to-top");
    if (top) top.classList.toggle("show", window.scrollY > 700);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  var top = document.querySelector(".to-top");
  if (top) top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
})();
