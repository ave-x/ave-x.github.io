/* ave-x — site.js
   Five small things: header hairline, scroll reveal, reading progress,
   a local-time readout, and a tag filter that degrades to nothing if it
   fails. No dependencies. */

(function () {
  "use strict";

  var doc = document.documentElement;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------------------------------------------------- wall clock */
  var clocks = document.querySelectorAll("[data-clock]");
  if (clocks.length) {
    var fmt = null;
    /* newer engines label the offset ("GMT+2"); older ones need "short" */
    try {
      fmt = new Intl.DateTimeFormat("en-GB", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
        timeZone: "Africa/Cairo",
        timeZoneName: "shortOffset",
      });
      fmt.format(new Date());
    } catch (err) {
      try {
        fmt = new Intl.DateTimeFormat("en-GB", {
          hour: "2-digit",
          minute: "2-digit",
          hour12: false,
          timeZone: "Africa/Cairo",
          timeZoneName: "short",
        });
        fmt.format(new Date());
      } catch (err2) {
        fmt = null;
      }
    }
    if (fmt) {
      var setClock = function () {
        var text = fmt.format(new Date()); /* e.g. "22:41 GMT+2" */
        clocks.forEach(function (el) {
          el.textContent = text;
        });
      };
      setClock();
      window.setInterval(setClock, 30000);
    }
  }

  /* ---------------------------------------------------------- masthead */
  var masthead = document.querySelector(".masthead");
  if (masthead) {
    var setScrolled = function () {
      masthead.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    setScrolled();
    window.addEventListener("scroll", setScrolled, { passive: true });
  }

  /* ----------------------------------------------------------- reveals */
  var targets = document.querySelectorAll(
    ".section__head, .list > *, .cards > *, .plate, .approach__text > *, .dual, .field__item"
  );

  if (!reduced && "IntersectionObserver" in window && targets.length) {
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.12 }
    );

    targets.forEach(function (el, i) {
      el.setAttribute("data-reveal", "");
      el.style.transitionDelay = (i % 5) * 55 + "ms";
      io.observe(el);
    });
  }

  /* ---------------------------------------------------- reading progress */
  var bar = document.getElementById("progress-bar");
  var article = document.getElementById("article-body");
  if (bar && article) {
    var tick = function () {
      var rect = article.getBoundingClientRect();
      var top = rect.top + window.scrollY;
      var start = top - window.innerHeight * 0.35;
      var end = top + rect.height - window.innerHeight * 0.6;
      var pct = ((window.scrollY - start) / Math.max(1, end - start)) * 100;
      bar.style.width = Math.max(0, Math.min(100, pct)).toFixed(2) + "%";
    };
    tick();
    window.addEventListener("scroll", tick, { passive: true });
    window.addEventListener("resize", tick);
  }

  /* -------------------------------------------------------- tag filter */
  var list = document.getElementById("post-list");
  var chips = document.querySelectorAll(".chip[data-tag]");
  var status = document.getElementById("filter-status");
  var empty = document.getElementById("empty-state");

  if (list && chips.length) {
    var rows = Array.prototype.slice.call(list.querySelectorAll("[data-tags]"));

    var apply = function (tag) {
      var shown = 0;
      var liveTags = {};

      rows.forEach(function (row) {
        var tags = (row.getAttribute("data-tags") || "").split(" ").filter(Boolean);
        var match = !tag || tags.indexOf(tag) !== -1;
        row.hidden = !match;
        if (match) {
          shown += 1;
          tags.forEach(function (t) { liveTags[t] = true; });
        }
      });

      /* facet the chips: only keep tags that still have something behind them */
      chips.forEach(function (chip) {
        var t = chip.getAttribute("data-tag");
        var on = t === tag;
        chip.classList.toggle("is-on", on);
        chip.setAttribute("aria-pressed", on ? "true" : "false");
        if (t) chip.hidden = !liveTags[t];
      });

      if (status) {
        status.textContent = shown === rows.length
          ? rows.length + " posts"
          : shown + " of " + rows.length + " posts \u00b7 " + tag;
      }
      if (empty) empty.hidden = shown !== 0;
    };

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        apply(chip.getAttribute("data-tag") || "");
      });
    });

    /* a chip can be linked from elsewhere: /analysis/#llm */
    var hash = window.location.hash.replace("#", "");
    if (hash) {
      var match = document.querySelector('.chip[data-tag="' + hash + '"]');
      if (match) apply(hash);
    }
  }

  /* --------------------------------------------------- external links */
  document.querySelectorAll('a[href^="http"]').forEach(function (link) {
    if (link.hostname && link.hostname !== window.location.hostname) {
      link.setAttribute("rel", "noopener noreferrer");
    }
  });
})();
