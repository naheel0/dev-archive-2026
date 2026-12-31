/* The 2026 Archive — small interactions only. No dependencies. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------------------------------------------------- reveal */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          revealObserver.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    revealEls.forEach(function (el) { revealObserver.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---------------------------------------------------------- count up */
  function formatCount(n) {
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }
  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    if (isNaN(target)) return;
    if (reduceMotion) { el.textContent = formatCount(target); return; }
    var start = performance.now();
    var duration = 1400;
    function tick(now) {
      var t = Math.min(1, (now - start) / duration);
      var eased = 1 - Math.pow(1 - t, 4);
      el.textContent = formatCount(Math.round(target * eased));
      if (t < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
  var counters = document.querySelectorAll(".stat__num[data-count]");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var countObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          countUp(entry.target);
          countObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { countObserver.observe(el); });
  }

  /* ---------------------------------------------------------- heatmap tooltip */
  var tip = document.getElementById("hmtip");
  var hmGrid = document.querySelector(".hm__grid");
  if (tip && hmGrid) {
    function showTip(cell) {
      tip.textContent = cell.getAttribute("data-label") || "";
      tip.hidden = false;
      var r = cell.getBoundingClientRect();
      var x = r.left + r.width / 2;
      var y = r.top;
      var half = tip.offsetWidth / 2;
      x = Math.max(half + 8, Math.min(window.innerWidth - half - 8, x));
      if (y - tip.offsetHeight - 12 < 8) {
        tip.style.transform = "translate(-50%, 14px)";
      } else {
        tip.style.transform = "translate(-50%, calc(-100% - 10px))";
      }
      tip.style.left = x + "px";
      tip.style.top = y + "px";
    }
    hmGrid.addEventListener("pointerover", function (e) {
      var cell = e.target.closest(".hm__cell[data-label]");
      if (cell) showTip(cell);
    });
    hmGrid.addEventListener("pointermove", function (e) {
      var cell = e.target.closest(".hm__cell[data-label]");
      if (cell) showTip(cell);
    });
    hmGrid.addEventListener("pointerout", function (e) {
      if (e.target.closest(".hm__cell[data-label]") && !e.relatedTarget?.closest?.(".hm__cell[data-label]")) {
        tip.hidden = true;
      }
    });
    window.addEventListener("scroll", function () { tip.hidden = true; }, { passive: true });
  }

  /* ---------------------------------------------------------- post tag filter */
  var filters = document.querySelectorAll(".filter");
  var postEls = Array.prototype.slice.call(document.querySelectorAll("#postlist .post"));
  var emptyMsg = document.getElementById("postsempty");
  if (filters.length && postEls.length) {
    filters.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var want = btn.getAttribute("data-filter");
        filters.forEach(function (b) {
          var active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        var shown = 0;
        postEls.forEach(function (post) {
          var tags = (post.getAttribute("data-tags") || "").split(/\s+/);
          var match = want === "all" || tags.indexOf(want) !== -1;
          post.hidden = !match;
          if (match) shown++;
        });
        if (emptyMsg) emptyMsg.hidden = shown !== 0;
      });
    });
  }

  /* ---------------------------------------------------------- section nav highlight */
  var navLinks = Array.prototype.slice.call(document.querySelectorAll(".topnav a"));
  var sections = navLinks.map(function (a) { return document.querySelector(a.getAttribute("href")); }).filter(Boolean);
  if ("IntersectionObserver" in window && sections.length) {
    var visible = {};
    var navObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { visible[entry.target.id] = entry.isIntersecting; });
      var currentId = "";
      sections.forEach(function (s) { if (visible[s.id]) currentId = s.id; });
      if (!currentId) return;
      navLinks.forEach(function (a) {
        a.classList.toggle("is-current", a.getAttribute("href") === "#" + currentId);
      });
    }, { rootMargin: "-35% 0px -55% 0px" });
    sections.forEach(function (s) { navObserver.observe(s); });
  }
})();
