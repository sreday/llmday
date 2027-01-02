/* "Sister brands" on the home page: turns the floating pictures into the real 3D stickers, drawn by the header's own engine (stage3d.js).
   Only on computers that cope, and only when the section comes near the screen; everyone else keeps the pictures. The same file in sreday, llmday and platformday. */
const row = document.querySelector(".sis"), want = (location.search.match(/[?&]header=(flat|3d|still)\b/) || [])[1];
// Conf42 has no header of its own here, so its light and colours stand in this file (left and right: the engine wants two solids, they are never drawn)
export const CONF42 = { a: "#7ea2d2", b: "#335eea", rimL: "#7c69ef", rimR: "#2f9be8", rim: [8, 7], key: "#c9d8ff", sky: "#5f86ff", ground: "#1a2fa0", left: "layers", right: "layers",
  pillow: { glow: 0.3, base: null, sheen: 0.8, toe: 0.5 }, ink: { color: "#fbfbfc", metal: 0.55, rough: 0.22, emit: 0.62 } };

function copes() {
  if (!row || row.dataset["3d"] === "off" || want === "flat" || want === "still") return false;
  if (!window.DecompressionStream || !window.WebGL2RenderingContext || !window.IntersectionObserver || !window.ResizeObserver) return false;
  if (want === "3d") return true;
  const net = navigator.connection || {}; let was; try { was = sessionStorage.getItem("hx"); } catch (e) {}
  return !(matchMedia("(pointer: coarse)").matches || /Android|iPhone|iPad|iPod|Mobi|FBAN|FBAV|Instagram|LinkedInApp/.test(navigator.userAgent) || (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
    || matchMedia("(prefers-reduced-motion: reduce)").matches || net.saveData || /2g|3g/.test(net.effectiveType || "") || (navigator.deviceMemory || 8) <= 2 || (navigator.hardwareConcurrency || 8) <= 2
    || was === "weak" || was === "flat");   // the header found out that this device is too slow
}

async function start() {
  const here = new URL(".", import.meta.url), [{ BRANDS }, { POSE, Renderer, unpack }] = await Promise.all([import(new URL("stage-cards.js", here)), import(new URL("stage3d.js", here))]);
  const P = POSE.sticker, list = []; let gone = false, seen = false, raf = 0, last = 0, t = 0, ease = 0, late = 0, px = null, py = 0;
  const off = new AbortController(), on = (el, ev, f) => el.addEventListener(ev, f, { signal: off.signal, passive: true });
  // back to the pictures, for good
  function flat() { if (gone) return; gone = true; cancelAnimationFrame(raf); off.abort(); size.disconnect(); look.disconnect(); for (const s of list) { s.img.style.opacity = ""; s.c.remove(); try { s.r.stop(); } catch (e) {} } }
  function measure() { const D = Math.min(devicePixelRatio || 1, 2); for (const s of list) { const w = Math.round(s.box.clientWidth * D); if (s.c.width !== w) s.c.width = s.c.height = w; s.r.fine = D >= 1.5 ? 1.5 : 2; } if (!raf) draw(0); }
  function draw(dt) {
    ease = Math.min(1, ease + dt / 1.6); t += dt * ease; const S = Math.sin, k = 1 - Math.exp(-dt * 3);
    for (const s of list) {
      if (px !== null && dt) { const b = s.a.getBoundingClientRect(), to = (v, m) => Math.max(-1, Math.min(1, v / m)); s.x += (to(px - b.left - b.width / 2, innerWidth / 2) - s.x) * k; s.y += (to(py - b.top - b.height / 2, innerHeight / 2) - s.y) * k; }
      const u = t * s.pace, w = s.c.width;
      s.r.draw([{ name: "sticker", x: w / 2, y: w / 2, unit: w / P.box, rx: P.rx + S(u * .45) * .1 + s.y * .2, ry: P.ry * Math.cos(u * .6) + S(u * .6) * .17 * s.way + s.x * .3, rz: P.rz + S(u * .35) * .04 }]);
    }
  }
  function step(now) { raf = 0; if (gone || !seen || document.hidden) { last = 0; return; } const dt = last ? now - last : 16; last = now; late = dt > 45 && dt < 1000 ? late + 1 : Math.max(0, late - .25); if (late > 20 && want !== "3d") return flat(); draw(Math.min(.1, dt / 1000)); raf = requestAnimationFrame(step); }
  const wake = () => { if (!raf && !gone && seen && !document.hidden && list.length) { last = 0; raf = requestAnimationFrame(step); } };
  const size = new ResizeObserver(() => measure()), look = new IntersectionObserver(e => { seen = e[e.length - 1].isIntersecting; wake(); });
  try {
    for (const [i, a] of [...row.querySelectorAll("a[data-brand]")].entries()) {
      const n = a.dataset.brand, box = a.querySelector(".sis-box"), img = box.querySelector("img"), c = document.createElement("canvas"); c.setAttribute("aria-hidden", "true"); c.width = c.height = 2; c.style.opacity = 0;
      const r = new Renderer(c, n === "conf42" ? CONF42 : BRANDS[n], await unpack(new URL("sisters/" + n + ".bin", here).href), { strict: want !== "3d" }); list.push({ a, box, img, c, r, x: 0, y: 0, pace: [1, .87, .94][i % 3], way: i % 2 ? -1 : 1 }); await r.ready();
      box.append(c); on(c, "webglcontextlost", flat);
    }
    measure(); for (const s of list) { s.c.style.opacity = ""; s.img.style.opacity = 0; }   // same place, same pose: the change cannot be seen
    size.observe(row); look.observe(row); on(document, "visibilitychange", wake); on(matchMedia("(prefers-reduced-motion: reduce)"), "change", flat);
    if (matchMedia("(hover: hover) and (pointer: fine)").matches) on(window, "pointermove", e => { px = e.clientX; py = e.clientY; });
  } catch (e) { flat(); row.dataset.why = e && e.message || e; }
}

if (copes()) {
  const near = () => new IntersectionObserver((e, w) => { if (e[e.length - 1].isIntersecting) { w.disconnect(); start(); } }, { rootMargin: "600px" }).observe(row);
  document.readyState === "complete" ? near() : addEventListener("load", near);
}
