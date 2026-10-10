/* Quiet motion for the Video Maker. One file; delete it and its <script> tags and the site is exactly as before.
 *
 * What it does (and only this):
 *   1. Processing screen: the heading, the step that becomes active and the tick of a finished step.
 *   2. Results: cards and Short/clip players enter one after another when a result loads, and when the clip list fills.
 *   3. Calendar: the week card, its sentence and its reminder buttons when they change.
 *   plus Lenis smooth wheel scrolling, driven by the GSAP ticker (touch scrolling stays the phone's own).
 *
 * It never changes layout, text or data: it watches the page (MutationObserver) and tweens what is already there.
 * Everything is off when the visitor asks for reduced motion, and it does nothing if the libraries did not load.
 * Every tween ends by clearing its inline styles, so an element can never be left faded or shifted.
 */
(function () {
  "use strict";
  var reduce = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
  var lenis = null;

  function can() { return !reduce.matches && !!window.gsap; }

  /* ---------- helpers (reusable: Motion.enter / Motion.pop / Motion.swap) ---------- */
  function list(x) { return Array.prototype.slice.call(x && x.length !== undefined && !x.nodeType ? x : [x]).filter(Boolean); }

  function settle(els) {   // however a tween ended, leave nothing inline
    window.setTimeout(function () {
      if (window.gsap) window.gsap.set(els, { clearProps: "opacity,visibility,transform" });
    }, 1600);
  }

  function enter(els, opts) {
    els = list(els);
    if (!can() || !els.length) return;
    var o = opts || {};
    els = els.slice(0, o.max || 14);   // a long list enters as a group; the rest simply appear
    window.gsap.fromTo(els, { opacity: 0, y: o.y == null ? 8 : o.y }, {
      opacity: 1, y: 0, duration: o.duration || 0.26, ease: "power2.out", stagger: o.stagger == null ? 0.035 : o.stagger,
      overwrite: "auto", clearProps: "opacity,visibility,transform", delay: o.delay || 0
    });
    settle(els);
  }

  function pop(el) {   // a finished step's tick
    if (!can() || !el) return;
    window.gsap.fromTo(el, { scale: 0.7 }, { scale: 1, duration: 0.24, ease: "back.out(2)", overwrite: "auto", clearProps: "transform" });
    settle([el]);
  }

  function swap(el) {   // text that just changed
    if (!can() || !el) return;
    window.gsap.fromTo(el, { opacity: 0.35, y: 3 }, { opacity: 1, y: 0, duration: 0.2, ease: "power1.out", overwrite: "auto", clearProps: "opacity,transform" });
    settle([el]);
  }

  /* ---------- Lenis, once, on the GSAP ticker ---------- */
  function startLenis() {
    if (lenis || reduce.matches || !window.Lenis || !window.gsap) return;
    try {
      lenis = new window.Lenis({ lerp: 0.14, smoothWheel: true, allowNestedScroll: true, anchors: true });
      window.gsap.ticker.add(function (t) { if (lenis) lenis.raf(t * 1000); });
      window.gsap.ticker.lagSmoothing(0);
    } catch (e) { lenis = null; }
  }
  function stopLenis() {
    if (!lenis) return;
    try { lenis.destroy(); } catch (e) { /* nothing to undo */ }
    lenis = null;
  }
  function onPreferenceChange() {
    if (reduce.matches) { stopLenis(); if (window.gsap) window.gsap.globalTimeline.clear(); } else startLenis();
  }
  if (reduce.addEventListener) reduce.addEventListener("change", onPreferenceChange);

  /* ---------- what to watch ---------- */
  function $(id) { return document.getElementById(id); }
  function shown(el) { return !!el && !el.classList.contains("hidden"); }

  // An element that just lost 'hidden' (screens and cards are shown by removing it).
  function watchReveal(el, fn) {
    if (!el) return;
    var was = shown(el);
    new MutationObserver(function () {
      var now = shown(el);
      if (now && !was) fn(el);
      was = now;
    }).observe(el, { attributes: true, attributeFilter: ["class"] });
  }
  function watchChildren(el, fn) {
    if (!el) return;
    new MutationObserver(function (recs) {
      var added = [];
      recs.forEach(function (r) { for (var i = 0; i < r.addedNodes.length; i++) if (r.addedNodes[i].nodeType === 1) added.push(r.addedNodes[i]); });
      if (added.length) fn(added);
    }).observe(el, { childList: true });
  }

  function init() {
    startLenis();

    /* 1. processing screen (index.html) */
    var working = $("working");
    watchReveal(working, function (el) { enter([el.querySelector("h2"), el.querySelector(".bar"), el.querySelector(".steps")], { stagger: 0.05, y: 6 }); });
    var steps = $("steps");
    if (steps) {
      var seen = new WeakMap();   // li -> last state, so a poll that rewrites the same class does nothing
      var read = function (li) { return li.classList.contains("done") ? "done" : li.classList.contains("active") ? "active" : ""; };
      Array.prototype.forEach.call(steps.children, function (li) { seen.set(li, read(li)); });
      new MutationObserver(function (recs) {
        recs.forEach(function (r) {
          var li = r.target.nodeType === 1 && r.target.parentNode === steps ? r.target : null;
          if (!li) { Array.prototype.forEach.call(steps.children, function (c) { if (!seen.has(c)) seen.set(c, read(c)); }); return; }
          var now = read(li), before = seen.get(li);
          seen.set(li, now);
          if (now === before) return;
          if (now === "done") pop(li.querySelector(".dot"));
          else if (now === "active") swap(li);
        });
      }).observe(steps, { attributes: true, attributeFilter: ["class"], subtree: true, childList: true });
    }
    var heading = $("step");
    if (heading) {
      var last = heading.textContent;
      new MutationObserver(function () {
        if (heading.textContent !== last) { last = heading.textContent; swap(heading); }
      }).observe(heading, { childList: true, characterData: true, subtree: true });
    }
    watchReveal($("safeLine"), function (el) { enter(el, { y: 4 }); });

    /* 2. results (index.html) */
    var done = $("done");
    watchReveal(done, function (el) {
      var cards = Array.prototype.filter.call(el.children, function (c) { return !c.classList.contains("hidden"); });
      enter(cards, { stagger: 0.045 });
    });
    watchChildren($("players"), function (nodes) { enter(nodes, { stagger: 0.06, y: 10 }); });
    watchChildren($("reorderList"), function (nodes) { enter(nodes, { stagger: 0.03, y: 6 }); });

    /* 2b. the My videos list, first time it fills */
    var listBox = $("list");
    if (listBox) {
      var filled = !!listBox.querySelector(".row, .vid, .item, .card:not(.empty)");
      new MutationObserver(function () {
        var rows = Array.prototype.slice.call(listBox.children).filter(function (c) { return !c.classList.contains("empty"); });
        if (!filled && rows.length) { filled = true; enter(rows, { stagger: 0.035, max: 12 }); }
        if (!rows.length) filled = false;
      }).observe(listBox, { childList: true });
    }

    /* 3. calendar (videos.html): the week card, its sentence, its reminder buttons */
    watchReveal($("weekCard"), function (el) { enter(el, { y: 6 }); });
    var weekText = $("weekText");
    if (weekText) {
      var lastWeek = weekText.innerHTML;
      new MutationObserver(function () {
        if (weekText.innerHTML !== lastWeek) { var first = !lastWeek; lastWeek = weekText.innerHTML; if (!first) swap(weekText); }
      }).observe(weekText, { childList: true, characterData: true, subtree: true });
    }
    watchChildren($("free"), function (nodes) { enter(nodes, { stagger: 0.03, y: 4 }); });
  }

  window.Motion = { enter: enter, pop: pop, swap: swap, lenis: function () { return lenis; }, enabled: can };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
