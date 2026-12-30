/* KAIROS v3.0.0 research site — language switch, copy buttons, reveal motion */
(function () {
  "use strict";

  var docEl = document.documentElement;
  var STORAGE_KEY = "kairos-lang";

  var META = {
    ar: {
      title: "كايروس KAIROS v3.0.0 — توليف الإطارات في الزمن الفعلي | الموقع البحثي",
      description: "كايروس v3.0.0: محرّك بحثي مفتوح المصدر بلغة Rust لتوليف الإطارات والعرض منخفض الكمون على الحواسيب المحمولة الهجينة. نتائج GPU مقاسة، حاكم مواعيد تنبؤي، سجل أدلة صادق، و35 عملًا بحثيًا مُتحقَّقًا."
    },
    en: {
      title: "KAIROS v3.0.0 — Real-Time Frame Synthesis & Low-Latency Presentation | Research Site",
      description: "KAIROS v3.0.0: an open-source Rust research engine for real-time frame synthesis and low-latency presentation on hybrid-laptop GPUs. Measured GPU benchmarks, a predictive deadline governor, an honest provenance ledger, and 35 verified works."
    }
  };

  function readInitialLang() {
    try {
      var params = new URLSearchParams(window.location.search);
      var q = params.get("lang");
      if (q === "ar" || q === "en") return q;
    } catch (e) { /* ignore */ }
    try {
      var stored = window.localStorage.getItem(STORAGE_KEY);
      if (stored === "ar" || stored === "en") return stored;
    } catch (e) { /* ignore */ }
    return "ar";
  }

  function applyLang(lang) {
    var isAr = lang !== "en";
    var code = isAr ? "ar" : "en";
    docEl.setAttribute("data-lang", code);
    docEl.setAttribute("lang", code);
    docEl.setAttribute("dir", isAr ? "rtl" : "ltr");

    document.title = META[code].title;
    var desc = document.querySelector('meta[name="description"]');
    if (desc) desc.setAttribute("content", META[code].description);
    var ogTitle = document.querySelector('meta[property="og:title"]');
    if (ogTitle) ogTitle.setAttribute("content", META[code].title);
    var ogDesc = document.querySelector('meta[property="og:description"]');
    if (ogDesc) ogDesc.setAttribute("content", META[code].description);

    var buttons = document.querySelectorAll("[data-lang-btn]");
    for (var i = 0; i < buttons.length; i++) {
      var b = buttons[i];
      b.setAttribute("aria-pressed", b.getAttribute("data-lang-btn") === code ? "true" : "false");
    }

    var imgs = document.querySelectorAll("img[data-alt-ar][data-alt-en]");
    for (var j = 0; j < imgs.length; j++) {
      var img = imgs[j];
      img.setAttribute("alt", isAr ? img.getAttribute("data-alt-ar") : img.getAttribute("data-alt-en"));
    }

    var labelled = document.querySelectorAll("[data-label-ar][data-label-en]");
    for (var k = 0; k < labelled.length; k++) {
      var el = labelled[k];
      el.setAttribute("aria-label", isAr ? el.getAttribute("data-label-ar") : el.getAttribute("data-label-en"));
      if (el.hasAttribute("title")) {
        el.setAttribute("title", isAr ? el.getAttribute("data-label-ar") : el.getAttribute("data-label-en"));
      }
    }

    try { window.localStorage.setItem(STORAGE_KEY, code); } catch (e) { /* ignore */ }

    try {
      var url = new URL(window.location.href);
      url.searchParams.set("lang", code);
      window.history.replaceState(null, "", url.toString());
    } catch (e) { /* ignore */ }
  }

  function init() {
    /* Hide-and-reveal is gated on this class so content stays visible if site.js fails to load. */
    docEl.classList.add("js-ready");
    applyLang(readInitialLang());

    var buttons = document.querySelectorAll("[data-lang-btn]");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener("click", function (ev) {
        var lang = ev.currentTarget.getAttribute("data-lang-btn");
        applyLang(lang === "en" ? "en" : "ar");
      });
    }

    /* Copy-to-clipboard */
    var status = document.getElementById("copy-status");
    var copyBtns = document.querySelectorAll("[data-copy]");
    for (var c = 0; c < copyBtns.length; c++) {
      copyBtns[c].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var targetId = btn.getAttribute("data-copy");
        var target = document.getElementById(targetId);
        if (!target) return;
        var text = target.textContent.replace(/^\s+|\s+$/g, "");

        function done() {
          btn.classList.add("is-copied");
          if (status) {
            status.textContent = docEl.getAttribute("data-lang") === "ar" ? "تم النسخ إلى الحافظة" : "Copied to clipboard";
          }
          window.setTimeout(function () { btn.classList.remove("is-copied"); }, 1800);
        }

        function fallback() {
          var ta = document.createElement("textarea");
          ta.value = text;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand("copy"); } catch (e) { /* ignore */ }
          document.body.removeChild(ta);
          done();
        }

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(done).catch(fallback);
        } else {
          fallback();
        }
      });
    }

    /* Scroll reveal (8px, 160ms, disabled for reduced motion) */
    var prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var items = document.querySelectorAll(".reveal");
    if (prefersReduced || !("IntersectionObserver" in window)) {
      for (var r = 0; r < items.length; r++) items[r].classList.add("in");
    } else {
      var io = new IntersectionObserver(function (entries) {
        for (var e = 0; e < entries.length; e++) {
          if (entries[e].isIntersecting) {
            entries[e].target.classList.add("in");
            io.unobserve(entries[e].target);
          }
        }
      }, { rootMargin: "0px 0px -6% 0px", threshold: 0.05 });
      for (var m = 0; m < items.length; m++) io.observe(items[m]);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
