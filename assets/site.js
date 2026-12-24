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
    var y = window.scrollY + 120, activeId = null;
    // use the current page order, which changes when the journal is sorted newest first
    days.filter(Boolean).slice().sort(function (a, b) {
      return a.getBoundingClientRect().top - b.getBoundingClientRect().top;
    }).forEach(function (d) {
      if (d.getBoundingClientRect().top + window.scrollY <= y) activeId = d.id;
    });
    navLinks.forEach(function (a) { a.classList.toggle("active", a.getAttribute("href") === "#" + activeId); });
    var top = document.querySelector(".to-top");
    if (top) top.classList.toggle("show", window.scrollY > 700);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  var top = document.querySelector(".to-top");
  if (top) top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  // Sort the journal oldest first (default) or newest first: days, the entries within each day,
  // the day links in the top bar, and the previous/next links at the foot of each day.
  (function () {
    var bar = document.getElementById("sortbar");
    var journal = document.getElementById("journal");
    if (!bar || !journal) return;
    var buttons = Array.prototype.slice.call(bar.querySelectorAll(".sort-btn"));
    var status = document.getElementById("sortbar-status");
    var nav = document.querySelector(".daynav");
    var KEY = "woodTripLogOrder";

    function kids(el) { return Array.prototype.slice.call(el.children); }
    function reverseChildren(el, keepFirst) {
      var list = kids(el);
      var head = keepFirst ? list.shift() : null;
      list.reverse();
      if (head) el.appendChild(head);
      list.forEach(function (c) { el.appendChild(c); });
    }
    function shortDate(iso) {
      var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      var p = iso.split("-");
      return parseInt(p[2], 10) + " " + months[parseInt(p[1], 10) - 1];
    }
    function updateDayFoot(order) {
      var sections = Array.prototype.slice.call(journal.querySelectorAll("section.day"));
      sections.forEach(function (sec, i) {
        var foot = sec.querySelector(".day-foot");
        if (!foot) return;
        var links = foot.querySelectorAll("a");
        var before = sections[i - 1], after = sections[i + 1];
        var left = links[0], right = links[links.length - 1];
        if (before) {
          left.setAttribute("href", "#" + before.id);
          left.textContent = "← " + shortDate(before.getAttribute("data-date"));
        } else {
          left.setAttribute("href", "#top");
          left.textContent = "↑ Top";
        }
        if (right && right !== left) {
          if (after) {
            right.hidden = false;
            right.setAttribute("href", "#" + after.id);
            right.textContent = shortDate(after.getAttribute("data-date")) + " →";
          } else {
            right.hidden = true;
          }
        } else if (after) {
          var a = document.createElement("a");
          a.setAttribute("href", "#" + after.id);
          a.textContent = shortDate(after.getAttribute("data-date")) + " →";
          foot.appendChild(a);
        }
      });
    }
    function apply(order, announce) {
      var newest = order === "newest";
      var parts = kids(journal).filter(function (c) { return c.classList.contains("journal-part"); });
      // parts: reverse the part groups for newest first
      var ordered = newest ? parts.slice().reverse() : parts.slice().sort(function (a, b) {
        return parts.indexOf(a) - parts.indexOf(b);
      });
      if (!newest) {
        // restore original part order from data stored on first run
        ordered = parts.slice().sort(function (a, b) { return (+a.dataset.idx) - (+b.dataset.idx); });
      }
      ordered.forEach(function (p) { journal.appendChild(p); });
      parts.forEach(function (p) {
        var items = kids(p).filter(function (c) { return !c.classList.contains("part"); });
        items.sort(function (a, b) { return (+a.dataset.idx) - (+b.dataset.idx); });
        if (newest) {
          // reverse, but keep each date-line note just before the day that follows it in time
          var rev = items.slice().reverse();
          for (var i = 0; i < rev.length; i++) {
            if (rev[i].classList.contains("dateline-note") && i > 0) {
              var note = rev.splice(i, 1)[0];
              rev.splice(i - 1, 0, note);
              i--;
            }
          }
          items = rev;
        }
        items.forEach(function (c) { p.appendChild(c); });
      });
      Array.prototype.slice.call(journal.querySelectorAll(".log")).forEach(function (log) {
        var arts = kids(log).filter(function (c) { return c.classList.contains("entry"); });
        arts.sort(function (a, b) { return (+a.dataset.idx) - (+b.dataset.idx); });
        if (newest) arts.reverse();
        arts.forEach(function (a) { log.appendChild(a); });
      });
      if (nav) {
        var links = kids(nav);
        links.sort(function (a, b) { return (+a.dataset.idx) - (+b.dataset.idx); });
        if (newest) links.reverse();
        links.forEach(function (a) { nav.appendChild(a); });
      }
      updateDayFoot(order);
      buttons.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-order") === order ? "true" : "false"); });
      document.documentElement.setAttribute("data-order", order);
      if (announce && status) status.textContent = newest ? "Showing newest first" : "Showing oldest first";
      try { localStorage.setItem(KEY, order); } catch (e) {}
      window.dispatchEvent(new Event("scroll"));
    }

    // remember original positions
    kids(journal).filter(function (c) { return c.classList.contains("journal-part"); }).forEach(function (p, i) {
      p.dataset.idx = i;
      kids(p).filter(function (c) { return !c.classList.contains("part"); }).forEach(function (c, j) { c.dataset.idx = j; });
    });
    Array.prototype.slice.call(journal.querySelectorAll(".log")).forEach(function (log) {
      kids(log).filter(function (c) { return c.classList.contains("entry"); }).forEach(function (a, i) { a.dataset.idx = i; });
    });
    if (nav) kids(nav).forEach(function (a, i) { a.dataset.idx = i; });

    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        var order = b.getAttribute("data-order");
        if (document.documentElement.getAttribute("data-order") === order) return;
        apply(order, true);
        var first = journal.querySelector("section.day");
        if (first && bar.getBoundingClientRect().top < 0) bar.scrollIntoView({ block: "start" });
      });
    });

    var saved = "oldest";
    try { saved = localStorage.getItem(KEY) || "oldest"; } catch (e) {}
    var hash = (location.hash || "").replace("#", "");
    if (hash === "newest" || hash === "oldest") saved = hash;
    bar.hidden = false;
    apply(saved === "newest" ? "newest" : "oldest", false);
  })();

})();
