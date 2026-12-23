/* The bar with the numbers and the buttons: makes the light inside its glass move. The bar is complete without this file (stage.css), and stays as it is there with
   "less motion", data saver, ?header=still, an old browser, no graphics chip, or any error. It draws only while it is on the screen, thirty pictures a second at most. */
(function () {
  "use strict";
  var bar = document.querySelector(".hxb-bar"), net = navigator.connection || {}, calm = matchMedia("(prefers-reduced-motion: reduce)");
  if (!bar || calm.matches || net.saveData || /[?&]header=still\b/.test(location.search) || !window.WebGL2RenderingContext || !window.IntersectionObserver || !window.ResizeObserver) return;
  var FRAG = `#version 300 es
precision highp float;
uniform vec2 R; uniform float D, T, rad, sheen; uniform vec4 B; uniform vec3 deep, lit;   // R: the canvas, B: the bar in it (px), D: device pixels to a px
out vec4 o;
float sat(float x){ return clamp(x, 0., 1.); }
float bell(float x){ return exp(-x * x); }
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float sd(vec2 p){ vec2 q = abs(p - .5 * (B.xy + B.zw)) - .5 * (B.zw - B.xy) + rad; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - rad; }
vec2 slope(vec2 p){ return normalize(vec2(sd(p + vec2(.5, 0.)) - sd(p - vec2(.5, 0.)), sd(p + vec2(0., .5)) - sd(p - vec2(0., .5))) + 1e-5); }
/* two soft fields that fold into each other, like ink in water, and now and then a sheen that passes */
vec3 glass(vec2 p){
  float t = T * .11, x = (p.x - .5 * (B.x + B.z)) / (.5 * (B.z - B.x)), h = (p.y - B.y) / (B.w - B.y); vec2 q = (p - .5 * (B.xy + B.zw)) / 340.; q.x -= t * .32;
  for (int i = 1; i < 4; i++){ float f = float(i); q.x += .56 / f * sin(f * q.y * 1.5 + t * 1.3 + f * .7); q.y += .46 / f * cos(f * q.x * 1.2 - t + f * 1.9); }
  vec2 f = .5 + .5 * vec2(sin(q.x * 1.6 + q.y * 1.1), sin(q.y * 2.1 - q.x * .7 + 1.2));
  vec3 c = mix(deep * .73, deep * 1.10, smoothstep(.05, .95, f.x)); c = mix(c, mix(deep, lit, .42), .55 * pow(smoothstep(.30, 1., f.y), 1.6));
  float w = (x * 5.2 + h * .55) - mix(-7.5, 7.5, fract(T * .062)); return c + mix(deep, lit, .35) * sheen * (.26 * bell(w / .95) + .17 * bell((w + 1.5) / .30));
}
/* the light that came through lies on the page under the bar, with a close shadow that lifts it off */
vec4 page(vec2 p){
  float a = exp(-max(sd(p - vec2(0., 16.)), 0.) / 14.) * .46 * smoothstep(B.y + 20., B.w + 4., p.y), s = exp(-max(sd(p - vec2(0., 5.)), 0.) / 7.) * .28 * smoothstep(B.y, B.w, p.y);
  vec2 e = min(p, R - p); return (vec4(min(mix(deep, lit, .40) * 1.1, 1.) * a, a) + vec4(.03, .04, .08, 1.) * s * (1. - a)) * sat(min(e.x, R.y - p.y) / 14.);
}
void main(){
  vec2 p = vec2(gl_FragCoord.x, R.y * D - gl_FragCoord.y) / D; float s = sd(p); vec4 bg = s > -1. ? page(p) : vec4(0.);
  float cov = sat(.5 - s * D); if (cov <= 0.){ o = bg; return; }
  float d = -s, up = 1. - sat(d / min(18., (B.w - B.y) * .2)), bend = 58. * up * up; vec2 n = slope(p);
  float a = sat(dot(n, normalize(vec2(-.35, -.94)))), b = sat(dot(n, normalize(vec2(.35, .94)))), l = bell((d - 1.) / .8);
  vec3 c = glass(p - n * bend); if (up > 0.){ c.r = glass(p - n * bend * .9).r; c.b = glass(p - n * bend * 1.1).b; }   // the edge bends the light, each colour a little differently
  c *= 1.08 - .16 * (p.y - B.y) / (B.w - B.y); c += mix(deep, lit, .35) * .34 * up * up;
  c += (.72 * a * a + .06) * l + .42 * b * b * l + .10 * a * bell((d - 7.) / 5.) + .22 * b * lit * bell((d - 7.) / 6.);
  o = vec4(clamp(c, 0., 1.) + (h21(gl_FragCoord.xy) - .5) / 255., 1.) * cov + bg * (1. - cov);
}`;
  var c, g, pr, U = {}, raf = 0, last = 0, t = 0, slow = 0, wait = 0, dpr = 1, seen = false, ro, io;
  function off() { clearTimeout(wait); cancelAnimationFrame(raf); raf = -1; if (ro) ro.disconnect(); if (io) io.disconnect(); bar.classList.remove("hxb-on"); if (c) c.remove(); }   // back to the still bar
  function start() {
    try {
      c = document.createElement("canvas"); c.className = "hxb-gl"; c.setAttribute("aria-hidden", "true"); c.addEventListener("webglcontextlost", off);
      g = c.getContext("webgl2", { premultipliedAlpha: true, antialias: false, powerPreference: "low-power", failIfMajorPerformanceCaveat: true }); if (!g) return;
      var late = g.getExtension("KHR_parallel_shader_compile"); pr = g.createProgram();
      [[g.VERTEX_SHADER, "#version 300 es\nvoid main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2. - 1., 0., 1.); }"], [g.FRAGMENT_SHADER, FRAG]].forEach(function (s) { var x = g.createShader(s[0]); g.shaderSource(x, s[1]); g.compileShader(x); g.attachShader(pr, x); });
      g.linkProgram(pr); (function ready() { if (late && !g.getProgramParameter(pr, late.COMPLETION_STATUS_KHR)) return setTimeout(ready, 60); try { run(); } catch (e) { off(); } })();
    } catch (e) { off(); }
  }
  function run() {
    if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(pr)); g.useProgram(pr);
    ["R", "D", "T", "rad", "sheen", "B", "deep", "lit"].forEach(function (n) { U[n] = g.getUniformLocation(pr, n); });
    bar.prepend(c); size(); draw(); ro = new ResizeObserver(function () { size(); draw(); }); ro.observe(c);
    io = new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; go(); }); io.observe(bar);
    document.addEventListener("visibilitychange", go); calm.addEventListener("change", go); bar.classList.add("hxb-on");
  }
  function size() {
    dpr = window.devicePixelRatio || 1; var d = Math.min(2, dpr), w = c.offsetWidth, h = c.offsetHeight, s = getComputedStyle(bar), rgb = function (n) { return s.getPropertyValue(n).split(",").map(function (v) { return v / 255; }); };
    c.width = Math.round(w * d); c.height = Math.round(h * d); g.viewport(0, 0, c.width, c.height); g.uniform2f(U.R, w, h); g.uniform1f(U.D, c.width / w); g.uniform1f(U.rad, parseFloat(s.borderTopLeftRadius)); g.uniform1f(U.sheen, +s.getPropertyValue("--sheen"));
    g.uniform4f(U.B, -c.offsetLeft, -c.offsetTop, bar.offsetWidth - c.offsetLeft, bar.offsetHeight - c.offsetTop); g.uniform3fv(U.deep, rgb("--deep")); g.uniform3fv(U.lit, rgb("--lit"));
  }
  function draw() { if (dpr !== (window.devicePixelRatio || 1)) size(); g.uniform1f(U.T, t + 20); g.drawArrays(g.TRIANGLES, 0, 3); }
  function go() { if (raf < 0) return; if (seen && !document.hidden && !calm.matches) { if (!raf) { last = 0; raf = requestAnimationFrame(frame); } } else { clearTimeout(wait); cancelAnimationFrame(raf); raf = 0; } }
  function frame(now) {
    var dt = last ? now - last : 0; if (last && dt < 28) { raf = requestAnimationFrame(frame); return; }
    slow = dt > 90 ? slow + 1 : Math.max(0, slow - .5); if (slow > 20) { raf = -1; return; }   // a computer that cannot keep up: the light stands still from here on
    last = now; t += Math.min(50, dt) / 1000; draw(); wait = setTimeout(function () { raf = requestAnimationFrame(frame); }, 20);   // asleep until the next picture: asking on every refresh kept phones busy (2026-12-23)
  }
  // nothing starts until the page has loaded, the bar is near the screen and the browser is idle
  function soon() { new IntersectionObserver(function (e, w) { if (e[e.length - 1].isIntersecting) { w.disconnect(); (window.requestIdleCallback || function (f) { setTimeout(f, 300); })(start, { timeout: 3000 }); } }, { rootMargin: "300px" }).observe(bar); }
  if (document.readyState === "complete") soon(); else addEventListener("load", soon);
})();
