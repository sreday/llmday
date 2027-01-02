/* The event cards of the home page come to life under the mouse: the four things on the card float and follow it, like the flat header. The card on the page is a picture and stays one everywhere else;
   the first time the mouse is on a card, this file lays the same card, made of its parts (the <template> beside the picture, placed by the EVENT CARDS part of stage.css), over it. Nothing is loaded
   before that. The blur of the glass cards rests from then on (.hxk-calm in stage.css, nobody can see the difference: the page behind them is smooth): with it a dot of 2 pixels moving on one card made the
   browser blur the page behind all of them again, 120 times a second, and kept a small built-in graphics chip 70 to 90% busy. Without it a live card costs what the flat header costs.
   Phones and tablets, "less motion", data saver, no graphics chip, an old browser, a computer that cannot keep up or any error: the picture. To look at the pictures: ?header=still; to switch it off for everyone: data-3d="still" on the header */
(function () {
  "use strict";
  var all = document.querySelectorAll(".card-splash > template"), hero = document.getElementById("home"), net = navigator.connection || {}, less = matchMedia("(prefers-reduced-motion: reduce)");
  if (!all.length || !all[0].content || hero && hero.getAttribute("data-3d") === "still" || !window.PointerEvent || !window.CSS || !CSS.supports("width", "1cqw") || !CSS.supports("translate", "1px") || !document.fonts) return;
  if (!matchMedia("(hover: hover) and (pointer: fine)").matches || less.matches || net.saveData || /2g|3g/.test(net.effectiveType || "") || /[?&]header=still\b/.test(location.search)) return;
  var live = [], on = null, raf = 0, last = 0, slow = 0, off = false, has;
  // the header may not have looked yet (it does when it is on the screen)
  function chip() {
    if (hero && hero.getAttribute("data-mode") === "3d") return true;
    if (hero && /graphics chip|webgl2/.test(hero.getAttribute("data-why"))) return false;
    if (has === undefined) try { var g = document.createElement("canvas").getContext("webgl2", { failIfMajorPerformanceCaveat: true }), x = g && g.getExtension("WEBGL_lose_context"); has = !!g; if (x) x.loseContext(); } catch (e) { has = false; }
    return has;
  }
  function wake(card) {
    var file = card.querySelector(".card-splash > template"), pic = card.querySelector(".hxk-pic"), k, parts;
    // the picture slides open first (splashQueue on the page); until then the next move of the mouse asks again
    if (off || !file || card.hxk || !pic || !pic.naturalWidth || pic.offsetHeight < pic.offsetWidth * .49) return;
    card.hxk = true;
    if (!chip()) return;
    k = document.importNode(file.content, true).querySelector(".hxk"); parts = [].slice.call(k.querySelectorAll("img"));
    file.parentNode.appendChild(k);
    Promise.all(parts.map(function (i) { return i.decode(); }).concat(document.fonts.load("800 20px Montserrat"), document.fonts.load("600 20px Montserrat"))).then(function () {
      var a = pic.getBoundingClientRect(), b = k.getBoundingClientRect();
      // it has to cover the picture to the pixel, or it goes
      if (off || Math.abs(a.top - b.top) + Math.abs(a.left - b.left) + Math.abs(a.width - b.width) + Math.abs(a.height - b.height) > 3) return k.remove();
      card.closest("section").classList.add("hxk-calm"); k.classList.add("hxk-on"); k.classList.toggle("hxk-rest", card !== on); live.push({ card: card, k: k, x: 0, y: 0, tx: 0, ty: 0 });
    }).catch(function () { k.remove(); });
  }
  function stop() { off = true; live.forEach(function (c) { c.k.remove(); }); live = []; }
  function step(now) {
    raf = 0; var gap = last ? now - last : 16, f = 1 - Math.exp(-Math.min(100, gap) * .006), busy = false; last = now;
    if (gap > 70 && gap < 1000 && ++slow > 12) return stop();
    live.forEach(function (c) {
      if (Math.abs(c.tx - c.x) + Math.abs(c.ty - c.y) < .002) return;
      c.x += (c.tx - c.x) * f; c.y += (c.ty - c.y) * f; busy = true;
      c.k.style.setProperty("--mx", c.x.toFixed(4)); c.k.style.setProperty("--my", c.y.toFixed(4));
    });
    if (busy) raf = requestAnimationFrame(step); else last = 0;
  }
  function follow(e) {
    var moved = false;
    on = e && e.pointerType === "mouse" && e.target.closest ? e.target.closest(".card") : null;
    if (on && !on.hxk) wake(on);
    live.forEach(function (c) {
      var x = 0, y = 0, r;
      if (c.card === on) { r = c.k.getBoundingClientRect(); x = Math.max(-1, Math.min(1, (e.clientX - r.left) / r.width * 2 - 1)); y = Math.max(-1, Math.min(1, (e.clientY - r.top) / r.height * 2 - 1)); }
      // without the mouse the things glide back and stand still
      c.k.classList.toggle("hxk-rest", c.card !== on);
      if (x !== c.tx || y !== c.ty) { c.tx = x; c.ty = y; moved = true; }
    });
    if (moved && !raf) raf = requestAnimationFrame(step);
  }
  document.addEventListener("pointermove", follow, { passive: true });
  document.addEventListener("pointerover", follow, { passive: true });
  document.documentElement.addEventListener("pointerleave", function () { follow(null); });
  if (less.addEventListener) less.addEventListener("change", function () { if (less.matches) stop(); });
})();
