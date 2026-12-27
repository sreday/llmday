/* The wide video on the home page, sized to the visitor's internet (Marek 2026-12-27: "work down the resolution, or
   hide it, on bad internet"). The page goes first: nothing of the video loads before the page is done and the block is
   near the screen.
   1. Speed = what the page's own files just took to arrive; the browser's own guess when that is higher or
      the files came from the cache.
   2. That picks the step (RUNGS), never more than the screen can show. Too slow for the last step, data saver or 2G:
      the block is gone, or a still picture if the visitor is already looking at it.
   3. Playing and it stalls: the next step down takes over at the same second, the last picture staying up meanwhile.
      It only ever goes down. Stalling on the last step: a still picture, and the download stops.
   What it chose is on the block: data-video="1080|720|540|360|still|hidden". */
(function () {
  var box = document.querySelector('.hero-video-wide');
  if (!box) return;
  var base = box.dataset.videos, av1 = !!document.createElement('video').canPlayType('video/mp4; codecs="av01.0.08M.08"');
  // name, file, megabits per second the visitor needs (about three times what the file takes)
  var RUNGS = [
    ['1080', av1 ? 'hero-21x9-av1.mp4?v=1' : 'hero-21x9-h264.mp4?v=1', av1 ? 5 : 7],
    ['720', av1 ? 'hero-21x9-720-av1.mp4?v=1' : 'hero-21x9-720-h264.mp4?v=1', av1 ? 2.5 : 3.5],
    ['540', 'hero.mp4?v=4', 1.4],
    ['360', 'hero-21x9-360.mp4?v=1', 0.6]
  ];
  var START = 5000, STALL = 1500;   // ms without a picture before stepping down: at the start, while playing
  var net = navigator.connection || {}, rung = -1, cur = null, next = null, timer = 0, near = false, ready = false, over = false, at = 0, probed = 0;

  function measured() {
    var t = performance.getEntriesByType ? performance.getEntriesByType('resource').concat(performance.getEntriesByType('navigation')) : [];
    t = t.filter(function (r) { return r.transferSize > 15000 && r.responseStart > 0 && !/\/videos\//.test(r.name); })
         .sort(function (a, b) { return a.responseStart - b.responseStart; });
    // the best stretch of at least 150 KB: files from other sites share the line unseen, so an average reads far too low
    var best = 0;
    t.forEach(function (_, i) {
      for (var bytes = 0, busy = 0, end = 0, k = i; k < t.length && bytes < 150000; k++) {
        bytes += t[k].transferSize;
        busy += Math.max(0, t[k].responseEnd - Math.max(end, t[k].responseStart));
        end = Math.max(end, t[k].responseEnd);
      }
      if (bytes >= 150000) best = Math.max(best, bytes * 8 / Math.max(busy, 1) / 1000);
    });
    return best;
  }
  // Safari and Firefox have no estimate of their own, and the page's files read too low there: once the page is done and
  // the line is free, time a small piece (150 KB or 2.5 seconds, whichever comes first)
  function probe(done) {
    var bytes = 0, first = 0, stop = new AbortController(), cut = setTimeout(function () { stop.abort(); }, 2500);
    function end() { clearTimeout(cut); if (first) probed = bytes * 8 / Math.max(performance.now() - first, 1) / 1000; done(); }
    fetch(base + RUNGS[3][1], { headers: { Range: 'bytes=0-149999' }, signal: stop.signal, cache: 'no-store' }).then(function (r) {
      var body = r.body.getReader(); first = performance.now();
      return (function more() { return body.read().then(function (c) { if (c.done) return; bytes += c.value.length; if (bytes >= 150000) { stop.abort(); return; } return more(); }); })();
    }).then(end, end);
  }
  function pick() {
    if (net.saveData || /2g/.test(net.effectiveType || '') || (window.matchMedia && matchMedia('(prefers-reduced-data: reduce)').matches)) return -1;
    var speed = Math.max(measured(), probed), px = box.clientWidth * Math.min(window.devicePixelRatio || 1, 2);
    var first = innerWidth < 768 || net.type === 'cellular' ? 2 : px <= 1280 ? 1 : 0;
    if (!speed) speed = net.downlink || 3.5; else if (net.downlink < 10) speed = Math.max(speed, net.downlink);   // 10 = the browser's ceiling, says nothing
    box.dataset.mbps = speed.toFixed(1);
    for (var i = first; i < RUNGS.length; i++) if (speed >= RUNGS[i][2]) return i;
    // without the browser's estimate a low figure is only a "not less than": try the smallest, a stall ends it
    return !net.downlink && speed >= 0.15 ? RUNGS.length - 1 : -1;
  }
  function drop(v) { if (v) { v.pause(); v.removeAttribute('src'); v.load(); v.remove(); } }
  function still() { over = true; clearTimeout(timer); drop(next); next = null; box.dataset.video = 'still';
    if (cur) { cur.pause(); if (cur.readyState < 2) { drop(cur); cur = null; } else freeze(cur); } }
  // keep the picture that is up, let go of the file: the rest of it is not fetched
  function freeze(v) {
    try { var c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d').drawImage(v, 0, 0); box.appendChild(c); drop(v); cur = null; } catch (e) {}
  }
  function wait(ms) { clearTimeout(timer); timer = setTimeout(function () { if (near && !document.hidden) down(); else wait(ms); }, ms); }
  function down() {
    var i = rung + 1;
    while (i < RUNGS.length - 1 && net.downlink < RUNGS[i][2] / 2) i++;   // the browser says it is far too slow for that one: skip it
    if (i < RUNGS.length) load(i); else still();
  }
  function load(i) {
    drop(next);
    rung = i;
    if (cur) at = cur.currentTime;
    var v = next = document.createElement('video'), up = false;
    v.muted = v.loop = v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
    v.preload = 'auto'; v.src = base + RUNGS[i][1];
    if (at) v.addEventListener('loadedmetadata', function () { v.currentTime = at; }, { once: true });
    if (cur) { cur.pause(); if (cur.readyState < 2) { drop(cur); cur = null; } else { freeze(cur); } }
    v.addEventListener('playing', function () {
      clearTimeout(timer);
      if (up) return;
      up = true; cur = v; next = null; v.style.opacity = 1; box.dataset.video = RUNGS[i][0];
      box.querySelectorAll('canvas').forEach(function (c) { c.remove(); });
      if (!near) v.pause();
    });
    v.addEventListener('waiting', function () { if (up && v === cur) wait(STALL); });
    v.addEventListener('error', function () { if (v === next || v === cur) down(); });
    box.appendChild(v);
    wait(START); play(v);
  }
  function play(v) {
    var p = v.play();
    if (p && p.catch) p.catch(function (e) { if (e.name === 'NotAllowedError') still(); });   // e.g. a phone saving battery
  }
  function go() {
    if (!ready || !near || over) return;
    var v = cur || next;
    if (v) return play(v);
    var i = pick();
    if (i < 0) still(); else load(i);
  }
  // only while the block is still below the screen, so nothing jumps under the visitor
  function hide() {
    if (over || pick() >= 0 || box.getBoundingClientRect().top <= innerHeight) return;
    over = true; box.dataset.video = 'hidden'; box.hidden = true;
  }
  function loaded() {
    clearInterval(early);
    function on() { ready = true; hide(); go(); }
    if (!net.downlink && window.fetch && window.AbortController && !net.saveData && measured() < RUNGS[0][2]) probe(on); else on();
  }
  var early = net.downlink && setInterval(hide, 4000);   // weak internet shows long before the page is done
  if (document.readyState === 'complete') setTimeout(loaded, 0); else addEventListener('load', function () { setTimeout(loaded, 0); });
  if (!('IntersectionObserver' in window)) { near = true; box.style.backgroundImage = 'url(' + base + 'hero-21x9-poster.webp?v=1)'; return; }
  new IntersectionObserver(function (es) {
    near = es[es.length - 1].isIntersecting;
    if (near) { if (!box.style.backgroundImage) box.style.backgroundImage = 'url(' + base + 'hero-21x9-poster.webp?v=1)'; go(); }
    else if (cur) { clearTimeout(timer); cur.pause(); }
  }, { rootMargin: '300px' }).observe(box);
})();
