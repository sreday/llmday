/* The header "on stage" of the home page and of the event pages (data-city: six things from the event's city): decides how much this device gets. The pictures already on the page are the header; this file can only add to them.
   3D (data-mode="3d"): computers that cope with it. Flat (data-mode="flat", data-why says why): phones and tablets, any doubt or any error; the pictures float, follow the
   mouse, and the terminal, chart and meter on them are live. Still pictures: "less motion", data saver, very old browsers, or if that fails too.
   For everyone: data-3d="off" on the header = no 3D, data-3d="still" = only the pictures. To look at one version: ?header=3d, ?header=flat, ?header=still */
(function () {
  "use strict";
  var hero = document.getElementById("home"), files = document.getElementById("hx-files"), KEY = "hx";
  if (!hero || !files || !hero.classList.contains("hx")) return;
  var want = (location.search.match(/[?&]header=(flat|3d|still)\b/) || [])[1], net = navigator.connection || {}, was;
  // the punchlines of the home page take turns, one every five seconds (they stand in data-lines, all on one line at one size, so nothing around them moves). Not with "less motion", and not while nobody sees them
  (function () {
    var p = document.getElementById("punch"), all = p ? (p.getAttribute("data-lines") || "").split("|") : [], n = p ? all.indexOf(p.textContent) : 0, seen = true, less = matchMedia("(prefers-reduced-motion: reduce)");
    if (all.length < 2) return;
    function put() { p.textContent = all[n]; try { sessionStorage.setItem("hx-line", n); } catch (e) {} }
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; }).observe(p);
    setInterval(function () {
      if (!seen || document.hidden || less.matches) return;
      n = (n + 1) % all.length; if (!p.animate) return put();
      p.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(-.2em)" }], { duration: 220, easing: "ease-in", fill: "forwards" }).onfinish = function () {
        this.cancel(); put(); p.animate([{ opacity: 0, transform: "translateY(.24em)" }, { opacity: 1, transform: "none" }], { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)" });
      };
    }, 5000);
  })();
  function flat(why) {
    hero.setAttribute("data-mode", "flat"); hero.setAttribute("data-why", why);
    var weak = /graphics chip|webgl2/.test(why); if (weak) slow = 13; else wake();   // no graphics chip: the pieces stay where they are, only what is on them moves
    if (calm.matches || net.saveData || /2g/.test(net.effectiveType || "") || want === "still" || hero.getAttribute("data-3d") === "still" || !files.content || !window.IntersectionObserver || !CanvasRenderingContext2D.prototype.roundRect) return;
    soon(function () { import(url(0)).then(function (kit) { return kit.live(hero, url(3), weak); }).then(function (s) { hero.hxf = s; }).catch(function () {}); });
  }
  function kept(v) { try { if (v === undefined) return sessionStorage.getItem(KEY); sessionStorage.setItem(KEY, v); } catch (e) { return null; } }
  // the flat pictures shift a little with the mouse once it is decided that they stay (stage.css says how much each one). A real mouse only, never with "less motion";
  // a computer that cannot keep up gets still pictures again. The 3D takes over from wherever they are (hold) and gives it back (free)
  var calm = matchMedia("(prefers-reduced-motion: reduce)"), stage = hero.querySelector(".hx-stage"), at = { x: 0, y: 0, tx: 0, ty: 0, held: false, hold: function () { at.held = true; stage.classList.remove("hx-follow"); }, free: function (x, y) { if (!at.held) return; at.x = x; at.y = y; at.held = false; wake(); } }, raf = 0, last = 0, slow = 0;
  function put() { stage.style.setProperty("--mx", at.x.toFixed(4)); stage.style.setProperty("--my", at.y.toFixed(4)); }
  function wake() { if (!raf && !at.held && slow < 13 && hero.getAttribute("data-mode")) { stage.classList.add("hx-follow"); last = 0; raf = requestAnimationFrame(step); } }
  function step(now) {
    raf = 0; if (at.held) return;
    if (last && now - last > 70 && ++slow > 12) { at.x = at.y = 0; put(); stage.classList.remove("hx-follow"); return; }
    var k = 1 - Math.exp(-(last ? Math.min(100, now - last) : 16) * .003); last = now; at.x += (at.tx - at.x) * k; at.y += (at.ty - at.y) * k; put();
    if (Math.abs(at.tx - at.x) + Math.abs(at.ty - at.y) > .002) raf = requestAnimationFrame(step);
  }
  if (matchMedia("(hover: hover) and (pointer: fine)").matches) addEventListener("pointermove", function (e) {
    if (e.pointerType === "touch") return; at.tx = calm.matches ? 0 : e.clientX / innerWidth * 2 - 1; at.ty = calm.matches ? 0 : e.clientY / innerHeight * 2 - 1;
    if (hero.getBoundingClientRect().bottom > 0) wake();
  }, { passive: true });
  function url(n) { return new URL(files.content.querySelectorAll("[src]")[n].getAttribute("src"), document.baseURI).href; }
  if (/off|still/.test(hero.getAttribute("data-3d"))) return flat("switched off");
  if (want === "flat" || want === "still") return flat("asked for");
  if (!files.content || !window.DecompressionStream || !window.WebGL2RenderingContext || !window.ResizeObserver || !window.IntersectionObserver || !CanvasRenderingContext2D.prototype.roundRect) return flat("older browser");
  if (want !== "3d") {
    // phones and tablets never load the 3D (Marek 2026-12-23: "ship only 2D version on mobile to optimize the experience"). An iPad calls itself a Mac, but no Mac has a touch screen
    if (matchMedia("(pointer: coarse)").matches || /Android|iPhone|iPad|iPod|Mobi/.test(navigator.userAgent) || (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)) return flat("phone or tablet");
    if (calm.matches) return flat("asked for less motion");
    if (net.saveData || /2g|3g/.test(net.effectiveType || "")) return flat("slow or metered connection");
    if ((navigator.deviceMemory || 8) <= 2 || (navigator.hardwareConcurrency || 8) <= 2) return flat("small device");
    if (/FBAN|FBAV|Instagram|LinkedInApp|; wv\)/.test(navigator.userAgent)) return flat("browser inside an app");
    was = kept(); if (was === "weak") return flat("no graphics chip, found earlier in this visit");
    if (was === "flat" || was === "trying") { kept("flat"); return flat("did not cope earlier in this visit"); }
  }
  soon(function () {
    var city = hero.getAttribute("data-city"); Promise.all([import(url(0)), import(url(1)), city ? import(files.content.querySelectorAll("[src]")[4] ? url(4) : url(1).replace("stage3d", "stage-city")) : null]).then(function (m) { return m[1].start(hero, { kit: m[0], model: url(2), city: city ? url(3) : "", things: m[2], force: want === "3d", kept: kept, flat: flat, hover: at }); }).then(function (s) { hero.hx = s; })
      .catch(function (e) { flat("error: " + (e && e.message || e)); });
  });
  // nothing is downloaded until the page has loaded, the header is on the screen and the browser is idle
  function soon(f) {
    function go() { new IntersectionObserver(function (e, w) { if (e[e.length - 1].isIntersecting) { w.disconnect(); (window.requestIdleCallback || function (g) { setTimeout(g, 300); })(f, { timeout: 4000 }); } }).observe(hero); }
    if (document.readyState === "complete") go(); else addEventListener("load", go);
  }
})();
