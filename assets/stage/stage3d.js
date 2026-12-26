/* Home header, the moving part. stage.js loads it after the page is done, and only on devices that passed its checks.
   Nothing here is needed for the header to work: without it the visitor keeps the flat pictures.
   No library: a small WebGL2 renderer for three solid pieces (the six things of a city: stage-city.js). The four cards come from stage-cards.js (handed over as kit).
   Where things sit is decided in stage.css alone; this file reads the pictures' boxes and draws in the same place. */

const TAU = Math.PI * 2, hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

/* ---------------- building solid shapes ---------------- */
// one growing list of points: position, direction it faces, colour + roughness, own light + metalness
class Solid {
  constructor(){ this.p = []; this.n = []; this.c = []; this.e = []; this.f = []; this.i = []; this.m = null; this.glow = []; this.at = null; }
  look(color, rough, metal, light = "#000000", lamp = 0){ this.m = { c: [...hex(color), rough * 255], e: [...hex(light), metal * 255], f: lamp }; return this; }
  point(p, n){ const T = this.at; if (T){ p = T.p(p); n = T.n(n); } this.p.push(...p); this.n.push(...n.map(v => v * 127)); this.c.push(...this.m.c); this.e.push(...this.m.e); this.f.push(this.m.f); return this.p.length / 3 - 1; }
  // put the next shapes at x, y, z, turned by a round one axis
  place(x = 0, y = 0, z = 0, axis = "y", a = 0){ const c = Math.cos(a), s = Math.sin(a), r = v => axis === "y" ? [v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c] : axis === "x" ? [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c] : [v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]];
    this.at = { n: r, p: v => { v = r(v); return [v[0] + x, v[1] + y, v[2] + z]; } }; return this; }
  box(w, h, d, r = 0.05, s = 2){          // a box with rounded edges
    const half = [w / 2 - r, h / 2 - r, d / 2 - r], A = [], N = 2 * s + 2; for (let i = 0; i <= s; i++) A.push([-Math.tan((s - i) / s * Math.PI / 4), -1]); for (let i = 0; i <= s; i++) A.push([Math.tan(i / s * Math.PI / 4), 1]);
    for (let ax = 0; ax < 3; ax++) for (const sg of [-1, 1]){ const u = (ax + 1) % 3, v = (ax + 2) % 3, o = this.p.length / 3;
      for (const [tu, su] of A) for (const [tv, sv] of A){ const n = [0, 0, 0]; n[ax] = sg; n[u] = tu; n[v] = tv; const l = Math.hypot(...n), q = [0, 0, 0]; n.forEach((x, k) => n[k] = x / l); q[ax] = sg * half[ax]; q[u] = su * half[u]; q[v] = sv * half[v]; this.point(q.map((x, k) => x + n[k] * r), n); }
      for (let i = 0; i < N - 1; i++) for (let j = 0; j < N - 1; j++){ const a = o + i * N + j, b = a + N; sg > 0 ? this.i.push(a, b, b + 1, a, b + 1, a + 1) : this.i.push(a, b + 1, b, a, a + 1, b + 1); } }
    return this; }
  lathe(prof, seg = 48){                  // a profile [radius, height, facing out, facing up] turned round the upright axis
    const o = this.p.length / 3, M = prof.length;
    for (let k = 0; k <= seg; k++){ const a = k / seg * TAU, c = Math.cos(a), s = Math.sin(a); for (const [r, y, nr, ny] of prof) this.point([r * c, y, r * s], [nr * c, ny, nr * s]); }
    for (let k = 0; k < seg; k++) for (let j = 0; j < M - 1; j++){ const a = o + k * M + j, b = a + M; this.i.push(a, b, a + 1, b, b + 1, a + 1); }
    return this; }
  disc(R, h, bev, seg = 48, st = 4){ const P = [[0, h / 2, 0, 1]]; for (let i = 0; i <= st; i++){ const a = i / st * Math.PI / 2; P.push([R - bev + Math.sin(a) * bev, h / 2 - bev + Math.cos(a) * bev, Math.sin(a), Math.cos(a)]); }
    for (let i = 0; i <= st; i++){ const a = Math.PI / 2 + i / st * Math.PI / 2; P.push([R - bev + Math.sin(a) * bev, -h / 2 + bev + Math.cos(a) * bev, Math.sin(a), Math.cos(a)]); } P.push([0, -h / 2, 0, -1]); return this.lathe(P, seg); }
  ball(r, seg = 28, st = 14){ const P = []; for (let i = 0; i <= st; i++){ const a = i / st * Math.PI; P.push([r * Math.sin(a), r * Math.cos(a), Math.sin(a), Math.cos(a)]); } return this.lathe(P, seg); }
  lamp(p, r, color){ this.glow.push([...p, r, ...hex(color)]); return this; }
}
const PIECES = {
  servers(B){ const s = new Solid(), BODY = "#3a4066";
    [0.41, -0.41].forEach((y, u) => { s.look(BODY, 0.42, 1).place(0, y, 0).box(2.4, 0.72, 1.3, 0.07); s.look("#05060c", 0.12, 0.2).place(0, y, 0.655).box(2.2, 0.52, 0.04, 0.02, 1);
      for (let i = 0; i < 6; i++) s.look(BODY, 0.42, 1).place(i * 0.16, y, 0.68).box(0.035, 0.30, 0.02, 0.008, 1);
      [[B.a, -0.92], [u ? B.red : B.a, -0.72]].forEach(([c, x]) => { s.look("#000000", 0.5, 0, c, 1).place(x, y, 0.68).ball(0.055, 14, 8); s.lamp([x, y, 0.74], 0.2, c); }); });
    return s; },
  database(B){ const s = new Solid(); for (let i = 0; i < 3; i++){ s.look("#a05c90", 0.36, 1).place(0, (1 - i) * 0.58, 0).disc(1, 0.7, 0.1); } return s; },
  // a processor: dark board, brushed lid, memory round it, gold contacts, two status lights
  chip(B){ const s = new Solid(); s.look("#12332a", 0.5, 0.5).place(0, 0, 0).box(2.3, 0.14, 2.3, 0.05); s.look("#9fb0ab", 0.34, 1).place(0, 0.17, 0).box(1.24, 0.22, 1.24, 0.06); s.look("#249a68", 0.3, 1).place(0, 0.3, 0).box(0.78, 0.07, 0.78, 0.03);
    s.look("#000000", 0.5, 0, B.a).place(0, 0.12, 0).box(1.34, 0.05, 1.34, 0.02, 1);
    for (const k of [-1, 1]) for (const j of [-0.42, 0.42]){ s.look("#0a0d10", 0.22, 0.4).place(k * 0.9, 0.13, j).box(0.32, 0.14, 0.62, 0.03, 1); s.look("#0a0d10", 0.22, 0.4).place(j, 0.13, k * 0.9).box(0.62, 0.14, 0.32, 0.03, 1); }
    for (let i = 0; i < 11; i++) for (const k of [-1, 1]){ const q = (i - 5) * 0.19; s.look("#c9a24a", 0.35, 1).place(q, 0, k * 1.16).box(0.09, 0.08, 0.05, 0.015, 1); s.look("#c9a24a", 0.35, 1).place(k * 1.16, 0, q).box(0.05, 0.08, 0.09, 0.015, 1); }
    [[1.02, 0.98], [0.86, 0.98]].forEach(([x, z]) => { s.look("#000000", 0.5, 0, B.a, 1).place(x, 0.12, z).ball(0.05, 14, 8); s.lamp([x, 0.17, z], 0.2, B.a); }); return s; },
  // a small net of nodes and links
  network(B){ const s = new Solid(), L = [[-0.85, [-0.42, 0.42]], [0, [-0.78, 0, 0.78]], [0.85, [-0.42, 0.42]]], P = L.map(([x, ys], c) => ys.map((y, k) => [x, y, (k % 2 ? 0.22 : -0.16) * (c === 1 ? 1 : -0.6)]));
    for (let c = 0; c < 2; c++) for (const a of P[c]) for (const b of P[c + 1]){ const d = b.map((v, k) => v - a[k]), len = Math.hypot(...d), ux = d.map(v => v / len), side = Math.hypot(ux[0], ux[2]), n1 = [ux[2] / side, 0, -ux[0] / side], n2 = [n1[1] * ux[2] - n1[2] * ux[1], n1[2] * ux[0] - n1[0] * ux[2], n1[0] * ux[1] - n1[1] * ux[0]];
      s.look("#6f8f86", 0.4, 1, "#0d3a29"); s.at = { n: v => [0, 1, 2].map(k => v[0] * n1[k] + v[1] * ux[k] + v[2] * n2[k]), p: v => [0, 1, 2].map(k => a[k] + v[0] * n1[k] + (v[1] + len / 2) * ux[k] + v[2] * n2[k]) }; s.lathe([[0.032, len / 2, 1, 0], [0.032, -len / 2, 1, 0]], 10); }
    P.forEach((col, c) => col.forEach(p => s.look(c === 1 ? "#249a68" : "#aebcb8", c === 1 ? 0.3 : 0.34, 1).place(...p).ball(c === 1 ? 0.27 : 0.23))); return s; },
  // two shipping containers, ribbed sides, doors, a status light each
  containers(B){ const s = new Solid(); [[0.03, 0.56, "#d98c17", 0.05], [-0.06, -0.56, "#3f4650", -0.04]].forEach(([x, y, col, turn]) => { const put = (px, py, pz) => s.place(x + px * Math.cos(turn) + pz * Math.sin(turn), y + py, -px * Math.sin(turn) + pz * Math.cos(turn), "y", turn);
      s.look(col, 0.44, 0.85); put(0, 0, 0).box(2.5, 1.02, 1.1, 0.04); for (let i = 0; i < 11; i++) for (const k of [-1, 1]) put(-1.05 + i * 0.21, 0, k * 0.56).box(0.105, 0.82, 0.07, 0.03, 1);
      for (const k of [-0.36, -0.13, 0.13, 0.36]) put(1.27, 0, k).box(0.04, 0.9, 0.035, 0.012, 1);
      s.look("#000000", 0.5, 0, B.a, 1); put(-1.05, 0.34, 0.63).ball(0.055, 14, 8); s.lamp([x - 1.05 + 0.03, y + 0.34, 0.69], 0.22, B.a); }); return s; },
  // three plates, one above the other
  layers(B){ const s = new Solid(); [[0.52, "#e2971d", 0.3], [0, "#8a6a45", 0.36], [-0.52, "#4a4d55", 0.4]].forEach(([y, c, r]) => { s.look(c, r, 1).place(0, y, 0).box(1.7, 0.2, 1.7, 0.07, 3); }); return s; },
};
// how each piece rests, how far it is looked at from, and how it moves: [amount, speed] round x, y, z
export const POSE = {
  sticker:    { box: 2.9, rx: 0.05, ry: 0.17, rz: 0.012, far: 8.1 },
  servers:    { box: 3.6, rx: 0.25, ry: 0.5, rz: 0, far: 30, mx: [0.12, 0.5], my: [0.35, 0.37], mz: [0.06, 0.3], bob: [1, 0.66], depth: 0.95 },
  database:   { box: 2.9, rx: 0.35, ry: 0.3, rz: -0.05, far: 30, mx: [0.08, 0.4], my: [0, 0], mz: [0.05, 0.31], bob: [-1, 0.72], depth: 1.4 },
  chip:       { box: 3.6, rx: 0.92, ry: 0.62, rz: 0, far: 30, mx: [0.12, 0.5], my: [0.35, 0.37], mz: [0.05, 0.3], bob: [1, 0.66], depth: 0.95 },
  network:    { box: 2.9, rx: 0.16, ry: 0.5, rz: 0, far: 30, mx: [0.12, 0.43], my: [0.6, 0.41], mz: [0.05, 0.31], bob: [-1, 0.72], depth: 1.4 },
  containers: { box: 3.6, rx: 0.36, ry: -0.62, rz: 0, far: 30, mx: [0.1, 0.5], my: [0.3, 0.37], mz: [0.05, 0.3], bob: [1, 0.66], depth: 0.95 },
  layers:     { box: 2.9, rx: 0.52, ry: 0.785, rz: 0, far: 30, mx: [0.1, 0.4], my: [0.5, 0.33], mz: [0.04, 0.31], bob: [-1, 0.72], depth: 1.4 },
  terminal:   { rx: -0.04, ry: 0.34, bob: [1, 0.61], depth: 1.4 }, chart: { rx: -0.04, ry: -0.38, bob: [-1, 0.68], depth: 0.5 }, ring: { rx: 0, ry: -0.3, bob: [1, 0.74], depth: 0.95 }, bar: { rx: 0, ry: -0.3, bob: [1, 0.74], depth: 0.95 }, pill: { rx: 0, ry: 0.25, bob: [-1, 0.79], depth: 1.4 },
};

const SWAY = [[0.5, 0.37, 0.30, 1, 0.61, 1.1], [0.43, 0.41, 0.31, -1, 0.68, 1.4], [0.47, 0.33, 0.28, -1, 0.72, 0.8], [0.4, 0.39, 0.33, 1, 0.66, 1.2], [0.52, 0.35, 0.27, -1, 0.74, 0.9], [0.45, 0.43, 0.32, 1, 0.7, 1.3]].map(([a, b, c, d, e, f]) => ({ mx: [0.09, a], my: [0.3, b], mz: [0.05, c], bob: [d, e], depth: f }));   // how the city items move, one line per place

/* ---------------- the one file per brand ---------------- */
export async function bytes(src){
  let buf = src instanceof ArrayBuffer ? src : await fetch(src).then(r => { if (!r.ok) throw new Error("file " + r.status); return r.arrayBuffer(); });
  if (new Uint8Array(buf, 0, 2)[0] === 0x1f) buf = await new Response(new Response(buf).body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  return buf; }
export async function unpack(src){
  const buf = await bytes(src);
  const v = new DataView(buf), u = new Uint8Array(buf), H = i => v.getUint16(i, true), F = i => v.getFloat32(i, true), [nv, nt, nl, ns] = [H(0), H(2), H(4), H(6)], [top, foot, R, q] = [F(8), F(12), F(16), F(20)], [ne, nc, an, gn] = [H(24), H(26), H(28), H(30)], sh = Array.from({ length: 27 }, (_, i) => F(32 + i * 4));
  let at = 140;
  const u16 = n => { const o = new Uint16Array(n); for (let i = 0; i < n; i++) o[i] = u[at + i] | u[at + n + i] << 8; at += 2 * n; return o; };
  const run = n => { const a = u16(n), o = new Int32Array(n); let s = 0; for (let i = 0; i < n; i++) o[i] = s += (a[i] >> 1) ^ -(a[i] & 1); return o; };
  const i8 = n => { const o = new Int8Array(buf, at, n); at += n; return o; };
  const rows = (w, h) => { const o = new Uint8Array(w * h); for (let y = 0, k = 0; y < h; y++) for (let x = 0, s = 0; x < w; x++, k++) o[k] = s = (s + u[at + k]) & 255; at += w * h; return o; };
  const px = [run(nv), run(nv), run(nv)], pn = [i8(nv), i8(nv), i8(nv)], pc = u16(nt * 3), pi = new Uint16Array(nt * 3); for (let i = 0, t = 0; i < pc.length; i++){ pi[i] = t - pc[i]; if (!pc[i]) t++; }
  const lx = [run(nl), run(nl)], lo = [i8(nl), i8(nl)], lw = [i8(nl), i8(nl)], ex = [run(ne), run(ne)], cap = [run(nc), run(nc), run(nc)], sizes = Array.from({ length: ns }, () => { const n = H(at); at += 2; return n; });
  const G = [0, 1, 2].map(() => { const o = u.slice(at, at + gn * gn); at += gn * gn; return o; }), ao = [rows(an, an), rows(an, an)], env = [];
  for (let l = 0, w = 128, h = 64; l < 5; l++, w >>= 1, h >>= 1){ const c = [rows(w, h), rows(w, h), rows(w, h)], o = new Float32Array(w * h * 4); for (let i = 0; i < w * h; i++) for (let k = 0; k < 4; k++) o[i * 4 + k] = k < 3 ? 2 ** (c[k][i] / 255 * 13 - 8) : 1; env.push({ w, h, o }); }
  // the pillow
  const cushion = base => { const pillow = new Solid(); pillow.look(base || "#ffffff", 0.85, 0); for (let i = 0; i < nv; i++) pillow.point([px[0][i] * q, px[1][i] * q, px[2][i] * q], [pn[0][i] / 127, pn[1][i] / 127, pn[2][i] / 127]); pillow.i = pi; return pillow; };
  // the letters: the outline raised to a wall with a rounded top edge
  const build = ink => { const s = new Solid(); s.look(ink.color, ink.rough, ink.metal, "#000000"); const P = (i, k) => lx[k][i] * q, O = (i, k) => lo[k][i] / 60 * R;
    for (let j = 0; j < 4; j++){ const a = Math.min(j, 2) * Math.PI / 4, S = Math.sin(a), C = Math.cos(a); for (let i = 0; i < nl; i++) s.point([P(i, 0) + O(i, 0) * (1 - S), P(i, 1) + O(i, 1) * (1 - S), j < 3 ? top - R * (1 - C) : foot], [-lw[0][i] / 127 * S, -lw[1][i] / 127 * S, C]); }
    for (let i = 0; i < ne; i++) s.point([ex[0][i] * q, ex[1][i] * q, top], [0, 0, 1]);
    const id = i => i < nl ? i : i - nl + nl * 4; for (let i = 0; i < nc; i++) s.i.push(id(cap[0][i]), id(cap[1][i]), id(cap[2][i]));
    for (let j = 0; j < 3; j++){ let o = 0; for (const n of sizes){ for (let i = 0; i < n; i++){ const a = o + i, b = o + (i + 1) % n; s.i.push(j * nl + b, j * nl + a, (j + 1) * nl + a, j * nl + b, (j + 1) * nl + a, (j + 1) * nl + b); } o += n; } }
    return s; };
  return { pillow: cushion, letters: build, G, gn, ao, an, env, sh };
}

/* ---------------- light and material ---------------- */
const VS = `#version 300 es
precision highp float;
uniform mat3 uR; uniform vec4 uC; uniform float uD;
layout(location=0) in vec3 aP; layout(location=1) in vec4 aN; layout(location=2) in vec4 aC; layout(location=3) in vec4 aE;
centroid out vec3 vP, vN; centroid out vec4 vC, vE; centroid out vec3 vT; centroid out float vF;
void main(){ vec3 p = uR * aP; vP = p; vN = uR * aN.xyz; vC = vec4(pow(aC.rgb, vec3(2.2)), aC.a); vE = vec4(pow(aE.rgb, vec3(2.2)), aE.a); vT = vec3(aP.x * .5 + .5, .5 - aP.y * .5, aN.z); vF = aN.w;
  float d = uD - p.z, n = uD - 2.6, f = uD + 2.6, w = d / uD; gl_Position = vec4(uC.xy * w + p.xy * uC.zw, ((f + n) * d - 2. * f * n) / ((f - n) * uD), w); }`;
const LIGHT = `
const float PI = 3.14159265;
vec3 studio(vec3 d, float r){ float l = r < .5 ? (r - .2) / .15 : r < .7 ? 2. + (r - .5) / .2 : 3. + (r - .7) / .3; return textureLod(tE, vec2(atan(d.z, d.x) * .15915494 + .5, acos(clamp(d.y, -1., 1.)) * .31830989), clamp(l, 0., 4.)).rgb; }
vec3 around(vec3 n){ return max(uS[0] * .282095 + .488603 * (uS[1] * n.y + uS[2] * n.z + uS[3] * n.x) + 1.092548 * (uS[4] * n.x * n.y + uS[5] * n.y * n.z + uS[7] * n.x * n.z) + uS[6] * .315392 * (3. * n.z * n.z - 1.) + uS[8] * .546274 * (n.x * n.x - n.y * n.y), 0.); }
vec3 tone(vec3 c){ c *= 1.05; float x = min(c.r, min(c.g, c.b)); c -= uToe * (x < .08 ? x - 6.25 * x * x : .04); float p = max(c.r, max(c.g, c.b)); if (p < .76) return c; float n = 1. - .0576 / (p - .52); c *= n / p; return mix(c, vec3(n), 1. - 1. / (.15 * (p - n) + 1.)); }`;
const FS = `
precision highp float;
centroid in vec3 vP, vN; centroid in vec4 vC, vE; centroid in vec3 vT; centroid in float vF; out vec4 o;
uniform float uD, uEnv, uGlow, uSheen, uEmit, uToe; uniform sampler2D tE; uniform vec3 uS[9], uL[3], uI[3], uLamp, uSky, uGround; uniform float uAlarm;
#ifdef PILLOW
uniform sampler2D tG, tA;
#endif
` + LIGHT + `
void main(){
  vec3 N = normalize(vN), V = normalize(vec3(0., 0., uD) - vP); float nv = clamp(dot(N, V), 1e-3, 1.);
  vec3 dn = max(abs(dFdx(vN)), abs(dFdy(vN))); float r = clamp(max(vC.a, .0525) + max(dn.x, max(dn.y, dn.z)), 0., 1.), a = r * r, a2 = a * a, m = vE.a;
  vec3 base = vC.rgb, own = vE.rgb; float shade = 1., open = 1.;
#ifdef PILLOW
  base = mix(vC.rgb, pow(texture(tG, vT.xy).rgb, vec3(2.2)), uEmit); vec2 s = texture(tA, vT.xy).rg; float front = smoothstep(.55, .95, vT.z); open = mix(1., s.r, front); shade = mix(1., s.g, front);
  own = base * uGlow * mix(1., open, .7); vec3 F0 = vec3(.0135);
#else
  own = mix(own * mix(1., 2.2, step(.5, vF)), uLamp, step(.5, vF) * uAlarm) + base * uEmit * uGlow * (1.22 - .34 * vT.y - .12 * vT.x); vec3 F0 = mix(vec3(.04), base, m);
#endif
  vec3 D = base * (1. - m) / PI, c = vec3(0.), sheen = vec3(0.);
  for (int i = 0; i < 3; i++){
    vec3 L = uL[i], h = normalize(L + V); float nl = clamp(dot(N, L), 0., 1.), nh = clamp(dot(N, h), 0., 1.), vh = clamp(dot(V, h), 0., 1.), q = nh * nh * (a2 - 1.) + 1.; if (nl <= 0.) continue;
    float G = .5 / max(nl * sqrt(a2 + (1. - a2) * nv * nv) + nv * sqrt(a2 + (1. - a2) * nl * nl), 1e-5); vec3 F = F0 + (1. - F0) * exp2((-5.55473 * vh - 6.98316) * vh), I = uI[i] * nl * (i == 0 ? shade : 1.);
    c += I * (D * (1. - F) + F * G * a2 / (PI * q * q));
#ifdef PILLOW
    sheen += I * 6.938 * pow(max(1. - nh * nh, .0078), 2.469) / (2. * PI) * clamp(1. / (4. * (nl + nv - nl * nv)), 0., 1.);
#endif
  }
  vec3 soft = around(N) * uEnv + mix(uGround, uSky, N.y * .5 + .5) / PI; vec4 t = r * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04); float a4 = min(t.x * t.x, exp2(-9.28 * nv)) * t.x + t.y; vec2 ab = vec2(-1.04, 1.04) * a4 + t.zw;
  c += (soft * D * PI + studio(reflect(-V, N), r) * uEnv * (F0 * ab.x + ab.y)) * open;
#ifdef PILLOW
  sheen += soft * open * clamp((exp(-5.2322 * nv + -.3526) + .02) / PI, 0., 1.) * PI; c = c * .843 + sheen * uSheen;
#endif
  o = vec4(tone(c + own), 1.);   // light as light: the picture it goes into turns it into colours
}`;
// a soft spot of light round a lamp
const GV = `#version 300 es
precision highp float; uniform mat3 uR; uniform vec4 uC; uniform float uD; uniform vec4 uP; layout(location=0) in vec2 aQ; out vec2 q;
void main(){ q = aQ; vec3 p = uR * uP.xyz; float w = (uD - p.z) / uD; gl_Position = vec4(uC.xy * w + (p.xy + aQ * uP.w) * uC.zw, 0., w); }`;
const GF = `#version 300 es
precision mediump float; in vec2 q; uniform vec3 uK; out vec4 o; void main(){ float d = max(0., 1. - length(q)); o = vec4(uK * d * d * d, 0.); }`;

// puts a finished piece in its place, shrunk to size. A pixel is the average of the points it was drawn with, taken over a little more than its own width and as light, not as numbers: that is what
// makes an edge calm. A bright edge on a dark page shows it most, so the dark of the page (uG) is part of the sum
const SV = `#version 300 es
uniform vec4 uB; out vec2 q; void main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; q = uB.xy + p * uB.zw; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const SF = `#version 300 es
precision highp float; in vec2 q; uniform sampler2D tB; uniform vec2 uS; uniform vec3 uG; uniform vec3 uV; out vec4 o;
vec3 colour(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(.0031)), vec3(1. / 2.4)) - .055, step(.0031, c)); }
vec4 look(vec2 p){ vec2 s = vec2(uS.x, -uS.y); return .25 * (texture(tB, p + uS) + texture(tB, p - uS) + texture(tB, p + s) + texture(tB, p - s)); }
void main(){ vec4 c = look(q); vec3 l = vec3(.3, .6, .1), all = c.rgb + uG * (1. - c.a);
  float a = 1. - (1. - c.a) * pow(dot(uG, l) / dot(all, l), .55); o = vec4(max(colour(all) - colour(uG) * (1. - a), 0.), a); if (uV.z > 0.){ c = look(q + uV.xy); o = c + o * (1. - c.a); } }`;
// how much room a shape needs: the corners of the box round it, and how far its furthest point is from the middle
const room = (...L) => { const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; let far = 0; const add = (x, y, z, r) => { [x, y, z].forEach((v, k) => { a[k] = Math.min(a[k], v - r); b[k] = Math.max(b[k], v + r); }); far = Math.max(far, Math.hypot(x, y, z) + r); };
  for (const [p, glow = []] of L){ for (let i = 0; i < p.length; i += 3) add(p[i], p[i + 1], p[i + 2], 0); for (const g of glow) add(g[0], g[1], g[2], g[3] * 1.7); } return { a, b, far }; };
const WIDE = 2048, MOST = 1e7;   // no piece is drawn wider than this, and the sheet they all lie on never has more points than that

export class Renderer {
  constructor(canvas, brand, data, { strict = true, keep = false, city = null, kit = null, more = {} } = {}){
    const gl = this.gl = canvas.getContext("webgl2", { alpha: true, antialias: false, depth: false, premultipliedAlpha: true, failIfMajorPerformanceCaveat: strict, preserveDrawingBuffer: keep });
    if (!gl) throw new Error("no webgl2");
    // no graphics chip = the processor would have to paint it all. Found out first, before anything heavy is prepared
    const chip = gl.getExtension("WEBGL_debug_renderer_info"); if (strict && /swiftshader|llvmpipe|softpipe|basic render|software/i.test(gl.getParameter(chip ? chip.UNMASKED_RENDERER_WEBGL : gl.RENDERER))){ const l = gl.getExtension("WEBGL_lose_context"); l && l.loseContext(); throw new Error("no graphics chip"); }
    this.fine = 2; this.size = [0, 0];   // fine: how many times larger than on the screen each piece is drawn (1 to 2)
    this.dark = [.0085, .006, .01];   // the page behind the pieces, as light
    this.canvas = canvas; this.B = brand; this.data = data; this.par = gl.getExtension("KHR_parallel_shader_compile");
    const lin = h => hex(h).map(v => (v / 255) ** 2.2); this.lin = lin;
    const prog = (v, f) => { const p = gl.createProgram(); [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); }); gl.linkProgram(p); return p; };
    this.P = { put: prog(SV, SF), solid: prog(VS, "#version 300 es\n" + FS), pillow: prog(VS, "#version 300 es\n#define PILLOW\n" + FS), ...city ? {} : { glow: prog(GV, GF) } }; this.city = city && new kit.City(gl, prog, city, { par: this.par, light: true, ...more });   // the things of a city bring their own shaders (stage-city.js)
  }
  // builds everything in small bites and resolves when the graphics driver has finished too, without holding up the page
  async ready(){ const { gl, B: brand, data, lin } = this, rest = () => new Promise(s => setTimeout(s)); await rest();
    const mesh = s => { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const put = (loc, arr, n, type, norm) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, type, norm, 0, 0); };
      const k = s.p.length / 3, n4 = new Int8Array(k * 4); for (let i = 0; i < k; i++){ n4[i * 4] = Math.round(s.n[i * 3]); n4[i * 4 + 1] = Math.round(s.n[i * 3 + 1]); n4[i * 4 + 2] = Math.round(s.n[i * 3 + 2]); n4[i * 4 + 3] = s.f[i] * 127; }
      put(0, new Float32Array(s.p), 3, gl.FLOAT, false); put(1, n4, 4, gl.BYTE, true); put(2, new Uint8Array(s.c), 4, gl.UNSIGNED_BYTE, true); put(3, new Uint8Array(s.e), 4, gl.UNSIGNED_BYTE, true);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); const idx = new Uint16Array(s.i); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW); gl.bindVertexArray(null); return { vao, n: idx.length, glow: s.glow, p: s.p }; };
    this.mesh = {}; for (const [n, f] of [["pillow", () => data.pillow(brand.pillow.base)], ["letters", () => data.letters(brand.ink)], ...this.city ? [] : [[brand.left, () => PIECES[brand.left](brand)], [brand.right, () => PIECES[brand.right](brand)]]]){ this.mesh[n] = mesh(f()); await rest(); }
    this.room = { sticker: room([this.mesh.pillow.p], [this.mesh.letters.p]) }; for (const n of this.city ? [] : [brand.left, brand.right]) this.room[n] = room([this.mesh[n].p, this.mesh[n].glow]); for (const m of Object.values(this.mesh)) delete m.p;
        this.quad = gl.createVertexArray(); gl.bindVertexArray(this.quad); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);
    const tex = (unit, wrap, min, fill) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, min); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); fill(); };
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    tex(0, gl.REPEAT, gl.LINEAR_MIPMAP_LINEAR, () => { gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 4); data.env.forEach((e, l) => gl.texImage2D(gl.TEXTURE_2D, l, gl.RGBA16F, e.w, e.h, 0, gl.RGBA, gl.FLOAT, e.o)); });
    const mixed = (n, ...ch) => { const o = new Uint8Array(n * n * ch.length); for (let i = 0; i < n * n; i++) ch.forEach((c, k) => o[i * ch.length + k] = c[i]); return o; };
    tex(1, gl.CLAMP_TO_EDGE, gl.LINEAR, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, data.gn, data.gn, 0, gl.RGB, gl.UNSIGNED_BYTE, mixed(data.gn, ...data.G)));
    tex(2, gl.CLAMP_TO_EDGE, gl.LINEAR_MIPMAP_LINEAR, () => { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG8, data.an, data.an, 0, gl.RG, gl.UNSIGNED_BYTE, mixed(data.an, ...data.ao)); gl.generateMipmap(gl.TEXTURE_2D); });
    this.sh = new Float32Array(data.sh);
    const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); }; this.L = new Float32Array([...unit([-2.5, 5, 6]), ...unit([-7, 2.5, -3.5]), ...unit([7, -1.5, -3.5])]);
    this.I = new Float32Array([...lin(brand.key || "#fff1dd").map(v => v * 2.1), ...lin(brand.rimL).map(v => v * brand.rim[0]), ...lin(brand.rimR).map(v => v * brand.rim[1])]);
    await rest(); const all = [...Object.values(this.P), ...this.city ? this.city.programs : []]; if (this.par) while (!all.every(p => gl.getProgramParameter(p, this.par.COMPLETION_STATUS_KHR))) await new Promise(r => setTimeout(r, 30));
    for (const p of all){ if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error("shader " + (gl.getProgramInfoLog(p) || gl.getShaderInfoLog(gl.getAttachedShaders(p)[1]))); p.u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++){ const u = gl.getActiveUniform(p, i); p.u[u.name.replace("[0]", "")] = gl.getUniformLocation(p, u.name); } if (this.city && !this.par) await rest(); }
    for (const p of [this.P.solid, this.P.pillow]){ const u = p.u; gl.useProgram(p); gl.uniform3fv(u.uS, this.sh); gl.uniform3fv(u.uL, this.L); gl.uniform3fv(u.uI, this.I); gl.uniform1f(u.uEnv, 0.42); gl.uniform3fv(u.uSky, this.lin(this.B.sky || "#6a86ff").map(v => v * 0.5)); gl.uniform3fv(u.uGround, this.lin(this.B.ground || "#4a1d3f").map(v => v * 0.5)); gl.uniform1i(u.tE, 0); if (u.tG){ gl.uniform1i(u.tG, 1); gl.uniform1i(u.tA, 2); } }
    if (this.city){ await this.city.surfacesReady(rest); this.city.light(brand, lin); for (const [k, c] of this.city.items.entries()){ this.mesh["c" + k] = this.city.mesh(c); this.room["c" + k] = room([c.p]); POSE["c" + k] = { box: 2.3, rx: c.pose[0], ry: c.pose[1], rz: c.pose[2], far: 9, ...SWAY[k % 6] }; await rest(); } }
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK); gl.clearColor(0, 0, 0, 0); return this; }
  // the sheet all pieces are drawn on, side by side: smoothed colour and depth, and a picture of the result
  sheet(w, h){ const gl = this.gl; if (this.big) [this.colour, this.depth].forEach(b => gl.deleteRenderbuffer(b)), gl.deleteTexture(this.flat), gl.deleteFramebuffer(this.big), gl.deleteFramebuffer(this.done); this.size = [w, h];
    const store = (f, at) => { const b = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, f, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, b); return b; };
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.big = gl.createFramebuffer()); this.colour = store(gl.SRGB8_ALPHA8, gl.COLOR_ATTACHMENT0); this.depth = store(gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, this.flat = gl.createTexture()); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.SRGB8_ALPHA8, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.done = gl.createFramebuffer()); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.flat, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null); }
  // finds every piece its place on the sheet: tallest first, in rows, two points apart
  pack(L, wide){ let x = 0, y = 0, row = 0; for (const q of L){ if (x && x + q.bw > wide){ x = 0; y += row + 2; row = 0; } q.bx = x; q.by = y; x += q.bw + 2; row = Math.max(row, q.bh); } return y + row; }
  // list: { name, x, y (centre, in canvas pixels), unit (canvas pixels per model unit), rx, ry, rz }; alarm 0..1
  draw(list, alarm = 0){ const gl = this.gl, W = this.canvas.width, H = this.canvas.height, B = this.B, jobs = [];
    for (const it of list){ const [a, b, c, d, e, f] = [Math.cos(it.rx), Math.sin(it.rx), Math.cos(it.ry), Math.sin(it.ry), Math.cos(it.rz), Math.sin(it.rz)], D = POSE[it.name].far;
      const R = [c * e, a * f + b * e * d, b * f - a * e * d, -c * f, a * e - b * f * d, b * e + a * f * d, d, -b * c, a * c], q = this.room[it.name], far = it.unit * q.far / Math.sqrt(1 - Math.min(0.9, q.far * q.far / D / D)); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      // the part of the screen it covers, in whole pixels
      for (let i = 0; i < 8; i++){ const X = i & 1 ? q.b[0] : q.a[0], Y = i & 2 ? q.b[1] : q.a[1], Z = i & 4 ? q.b[2] : q.a[2], w = D / Math.max(0.1, D - (R[2] * X + R[5] * Y + R[8] * Z)), u = it.x + (R[0] * X + R[3] * Y + R[6] * Z) * it.unit * w, v = it.y - (R[1] * X + R[4] * Y + R[7] * Z) * it.unit * w; x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); }
      x0 = Math.max(0, Math.floor(Math.max(x0, it.x - far) - 2)); y0 = Math.max(0, Math.floor(Math.max(y0, it.y - far) - 2)); x1 = Math.min(W, Math.ceil(Math.min(x1, it.x + far) + 2)); y1 = Math.min(H, Math.ceil(Math.min(y1, it.y + far) + 2)); const w = x1 - x0, h = y1 - y0; if (w < 1 || h < 1) continue;
      const m = this.mesh[it.name], over = m && (m.glass || m.glow && m.glow.length) ? { w, h } : null;   // glass and the glow of a lamp get a place of their own on the sheet
      jobs.push({ it, R, D, x0, y1, w, h, over, C: [(it.x - x0) / w * 2 - 1, 1 - (it.y - y0) / h * 2, it.unit * 2 / w, it.unit * 2 / h] }); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.clear(gl.COLOR_BUFFER_BIT); if (!jobs.length) return;
    const tall = jobs.flatMap(q => q.over ? [q, q.over] : [q]).sort((p, q) => q.h - p.h), scale = k => tall.forEach(q => { const f = Math.min(Math.max(Math.min(1, this.fine), this.fine * k), Math.max(Math.min(1, this.fine), WIDE / Math.max(q.w, q.h))); q.bw = Math.floor(q.w * f); q.bh = Math.floor(q.h * f); }); let k = this.k || 1; scale(k);
    if (this.for !== W + "x" + H + "x" + this.fine || tall.some(q => q.bw > this.size[0]) || this.pack(tall, this.size[0]) > this.size[1]){   // another size of window, or a piece has turned its long side: a new sheet with some room to spare
      const top = gl.getParameter(gl.MAX_RENDERBUFFER_SIZE); let best; for (k = 1; ; k *= 0.93){ scale(k); const widest = Math.max(...tall.map(q => q.bw)), all = tall.reduce((s, q) => s + q.bw * q.bh, 0); best = null; for (const m of [1, 1.15, 1.3, 1.5, 1.7, 2]){ const w = Math.min(top, Math.ceil(Math.max(widest * 1.12, Math.sqrt(all) * m))), h = Math.min(top, Math.ceil(this.pack(tall, w) * 1.12)); if (!best || w * h < best[0] * best[1]) best = [w, h]; } if (best[0] * best[1] <= MOST || this.fine * k <= 1) break; }
      this.k = k; this.for = W + "x" + H + "x" + this.fine; this.sheet(...best); this.pack(tall, best[0]); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.big); gl.disable(gl.BLEND); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    for (const { it, R, D, C, bx, by, bw, bh, over } of jobs){ gl.viewport(bx, by, bw, bh);
      const go = (p, m, set) => { gl.useProgram(p); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform4fv(p.u.uC, C); gl.uniform1f(p.u.uD, D); set && set(p.u); gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_SHORT, 0); };
      const lamp = u => { gl.uniform1f(u.uAlarm, alarm > 0 ? 1 : 0); gl.uniform3f(u.uLamp, 1.6 + 2.6 * alarm, 0.03, 0.02); };
      if (it.name === "sticker"){ const q = B.pillow; go(this.P.pillow, this.mesh.pillow, u => { gl.uniform1f(u.uToe, q.toe); gl.uniform1f(u.uGlow, q.glow); gl.uniform1f(u.uSheen, q.sheen); gl.uniform1f(u.uEmit, q.base ? 0 : 1); }); go(this.P.solid, this.mesh.letters, u => { lamp(u); gl.uniform1f(u.uToe, 0); gl.uniform1f(u.uEmit, 1); gl.uniform1f(u.uGlow, B.ink.emit); }); }
      else if (this.city){ this.city.draw(this.mesh[it.name], R, C, D); if (over){ gl.viewport(over.bx, over.by, bw, bh); this.city.glass(this.mesh[it.name], R, C, D); } }
      else { const m = this.mesh[it.name]; go(this.P.solid, m, u => { lamp(u); gl.uniform1f(u.uToe, 1); gl.uniform1f(u.uEmit, 0); gl.uniform1f(u.uGlow, 0); });
        if (over){ const p = this.P.glow; gl.viewport(over.bx, over.by, bw, bh); gl.useProgram(p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.disable(gl.DEPTH_TEST); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform4fv(p.u.uC, C); gl.uniform1f(p.u.uD, D); gl.bindVertexArray(this.quad);
          for (const g of m.glow){ const s = alarm > 0 ? 1.7 : 1; gl.uniform4f(p.u.uP, g[0], g[1], g[2], g[3] * s); const k2 = alarm > 0 ? 0.35 + 0.5 * alarm : 0.42; alarm > 0 ? gl.uniform3f(p.u.uK, k2, 0.08 * k2, 0.06 * k2) : gl.uniform3f(p.u.uK, g[4] / 255 * k2, g[5] / 255 * k2, g[6] / 255 * k2); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
          gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); } }
    }
    // all of it smoothed in one go, then every piece shrunk into its place, one over the other
    const [w, h] = this.size, u = this.P.put.u; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.big); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.done); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(this.P.put); gl.uniform1i(u.tB, 5); gl.uniform3fv(u.uG, this.dark); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, this.flat); gl.bindVertexArray(this.none ??= gl.createVertexArray());
    for (const q of jobs){ gl.viewport(q.x0, H - q.y1, q.w, q.h); gl.uniform4f(u.uB, q.bx / w, q.by / h, q.bw / w, q.bh / h); const far = q.it.name === "sticker" ? .36 : .3; gl.uniform2f(u.uS, far * q.bw / q.w / w, far * q.bh / q.h / h); q.over ? gl.uniform3f(u.uV, (q.over.bx - q.bx) / w, (q.over.by - q.by) / h, 1) : gl.uniform3f(u.uV, 0, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); }
  stop(){ const x = this.gl.getExtension("WEBGL_lose_context"); if (x) x.loseContext(); }
}

/* ---------------- the show ---------------- */
const median = a => a.slice().sort((x, y) => x - y)[a.length >> 1];
// city = the file with the six city items of an event page, things = stage-city.js that knows how to draw them; without them: the tools of the home page (two solids, four cards, the alert)
export async function start(hero, { kit, model, city = "", things = null, force = false, kept = () => {}, flat = () => {}, hover = { x: 0, y: 0, tx: 0, ty: 0, hold(){}, free(){} } }){
  const { BRANDS, SIGN, ALERT, SPOT, cards, cardCanvas, fit } = kit, B = BRANDS[hero.dataset.brand], stage = hero.querySelector(".hx-stage"), pic = n => stage.querySelector(".hx-" + n), phone = matchMedia("(pointer: coarse)").matches, calm = matchMedia("(prefers-reduced-motion: reduce)");
  const canvas = document.createElement("canvas"); canvas.className = "hx-gl"; canvas.setAttribute("aria-hidden", "true"); pic("logo").after(canvas);
  let gone = false, run = false, raf = 0, r = null, mx = 0, my = 0; const off = new AbortController(), on = (el, ev, f, o = {}) => el.addEventListener(ev, f, { ...o, signal: off.signal }), extra = [canvas], who = city ? ["c0", "c1", "c2", "c3", "c4", "c5", "logo"] : ["left", "right", "logo"], LOGO = who.length - 1, mesh = k => k === LOGO ? "sticker" : city ? who[k] : k ? B.right : B.left, solids = who.map(pic), shown = [];
  // back to the flat pictures, for good; safe to call at any time, any number of times
  function toFlat(why, remember = true){ if (gone) return; gone = true; run = false; cancelAnimationFrame(raf); off.abort(); watch.forEach(w => w.disconnect()); [...solids, ...shown].forEach(p => p.style.visibility = ""); extra.forEach(e => e.remove()); hero.style.cursor = ""; if (remember) kept(/graphics chip|webgl2/.test(why) ? "weak" : "flat"); flat(why); hover.free(mx, my); try { r && r.stop(); } catch (e) {} }
  const watch = [], alive = () => { if (gone) throw new Error("stopped"); };
  try {
    if (city && !things.light) return toFlat("files of two versions", false);   // right after an update a browser may still hold the older stage-city.js; the next page has both
    kept("trying"); on(window, "pagehide", () => kept() === "trying" && kept("ok")); on(window, "pageshow", e => e.persisted && kept("trying")); on(canvas, "webglcontextlost", e => { e.preventDefault(); toFlat("the graphics driver gave up"); }); on(calm, "change", () => calm.matches && !force && toFlat("asked for less motion", false));
    const [data, items] = await Promise.all([unpack(model), city ? bytes(city).then(things.unpackCity) : null]); alive(); r = new Renderer(canvas, B, data, { strict: !force, city: items, kit: things, more: phone ? { many: 1 } : {} }); await r.ready(); alive();
    if (!city) await Promise.race([Promise.all(["700 30px Montserrat", "800 40px Montserrat"].map(f => document.fonts.load(f))), new Promise(s => setTimeout(s, 1500))]); alive();
    // where the pictures are, in canvas pixels
    // The canvas always has exactly the pixels of the screen, and lies exactly on them (dpr of them per pixel of the page). STEPS: how many points a piece is drawn with per pixel of the page, best first; a device that cannot keep up goes down one step at a time
    const PLAIN = 2; let D = 0, dpr = 1, STEPS = [], step = 0;
    let W = 1, H = 1, tall = false, box = [], cardBox = {};
    const K = cards(B), names = city ? [] : ["terminal", "chart", B.bar ? "bar" : "ring", "pill"], C = {};
    for (const n of names){ const k = cardCanvas(n, 0.01); fit(k, n, pic(n).offsetWidth); K.draw[n](k.x); k.c.className = pic(n).className; k.c.setAttribute("aria-hidden", "true"); k.c.style.visibility = "hidden"; k.c.style.willChange = "transform"; k.c.style.translate = "none"; pic(n).after(k.c); C[n] = k; extra.push(k.c); }
    const sign = document.createElement("span"); sign.className = "hx-alert"; sign.innerHTML = SIGN; if (!city) stage.append(sign); extra.push(sign);
    function measure(){ W = stage.clientWidth; H = stage.clientHeight; const now = devicePixelRatio || 1, at = stage.getBoundingClientRect(), x = at.left + scrollX, y = at.top + scrollY;
      if (D !== now){ D = now; dpr = Math.min(D, phone ? 2 : 3); STEPS = (D < 1.5 ? [2 * D, 1.5 * D, D, 1] : [1.5 * Math.min(D, 2.2), Math.min(D, 2), 1.5, 1]).filter((v, k, a) => !k || v < a[k - 1]); step = Math.min(step, STEPS.length - 1); }   // also when the window moves to another screen, or the page is zoomed
      r.fine = STEPS[step] / dpr; tall = matchMedia("(max-width:640.98px),(max-width:699.98px) and (min-height:560.02px),(max-aspect-ratio:11/10)").matches; const on = v => Math.round(v * dpr), w = on(x + at.width) - on(x), h = on(y + at.height) - on(y); if (canvas.width !== w || canvas.height !== h){ canvas.width = w; canvas.height = h; } if (dpr === D) Object.assign(canvas.style, { left: on(x) / D - x + "px", top: on(y) / D - y + "px", width: w / D + "px", height: h / D + "px" }); else canvas.style.left = canvas.style.top = canvas.style.width = canvas.style.height = "";
      box = solids.map((p, k) => ({ name: mesh(k), x: p.offsetLeft + p.offsetWidth / 2, y: p.offsetTop + p.offsetHeight / 2, u: p.offsetWidth / POSE[mesh(k)].box }));
      for (const n of names){ const s = getComputedStyle(pic(n)); cardBox[n] = { rx: -parseFloat(s.getPropertyValue("--rx") || 0) * TAU / 360, ry: parseFloat(s.getPropertyValue("--ry") || 0) * TAU / 360, tw: pic(n).offsetWidth }; if (fit(C[n], n, cardBox[n].tw)) K.draw[n](C[n].x); } }
    const go = n => { step = n; measure(); }; go(0);
    // mx, my: how far the pieces have shifted with the mouse (taken over from the flat pictures); lx, ly: how far they have turned with it
    let tmx = 0, tmy = 0, lx = 0, ly = 0, t = 0, ease = 0; const turn = { on: false, x: 0, y: 0, rx: 0, ry: 0, vx: 0, vy: 0, calm: 1 };
    // everything starts exactly where the flat pictures are (t = 0) and leaves from there
    function draw(dt){ ease = Math.min(1, ease + dt / 1.6); t += dt * ease; const S = Math.sin, fade = 1 - Math.exp(-dt * 3); mx += (tmx - mx) * fade; my += (tmy - my) * fade; lx += (tmx - lx) * fade; ly += (tmy - ly) * fade;
      const since = t - ALERT.first, into = since - Math.floor(since / ALERT.every) * ALERT.every, alarm = !city && since >= 0 && into < ALERT.lasts, unit = tall ? Math.min(W, H * 0.5) : H, beat = alarm ? 0.35 + 0.65 * (S(t * 10) > 0) : 0, sway = Math.min(H, W * 0.76);
      const list = box.map(b => { const p = POSE[b.name], bob = p.bob ? p.bob[0] * S(t * p.bob[1]) * 0.026 * unit : (Math.cos(t * 0.7) - 1) * 0.008 * unit, d = p.depth ?? 0.5; let rx = p.rx, ry = p.ry, rz = p.rz;
        if (b.name === "sticker"){ turn.calm += ((turn.on ? 0 : 1) - turn.calm) * Math.min(1, dt * 2.4);
          if (!turn.on){ const k = Math.pow(0.94, dt * 60), near = v => Math.round(v / TAU) * TAU; turn.ry += turn.vy * dt * 60; turn.rx += turn.vx * dt * 60; turn.vy *= k; turn.vx *= k; const back = 1 - Math.pow(0.982, dt * 60); turn.ry += (near(turn.ry) - turn.ry) * back; turn.rx += (near(turn.rx) - turn.rx) * back; }
          const c = turn.calm; rx = p.rx * c + turn.rx + (S(t * 0.45) * 0.10 + ly * 0.18) * c; ry = turn.ry + (p.ry * Math.cos(t * 0.6) + S(t * 0.6) * 0.17 + lx * 0.21) * c; rz = p.rz * c + S(t * 0.35) * 0.04 * c; }
        else { rx += S(t * p.mx[1]) * p.mx[0] + ly * 0.1; ry += S(t * p.my[1]) * p.my[0] + lx * 0.15; rz += S(t * p.mz[1]) * p.mz[0]; }
        return { name: b.name, x: (b.x - mx * d * 0.0224 * sway) * dpr, y: (b.y + bob + (p.bob ? my : Math.min(0, my)) * d * 0.015 * sway) * dpr,   // the logo only ever rises from its place: the words hang right under it
          unit: b.u * dpr, rx, ry, rz }; });
      r.draw(list, beat);
      if (!city) for (const n of K.step(t, alarm)) K.draw[n](C[n].x);
      for (const n of names){ const p = POSE[n], b = cardBox[n], w = p.bob[1]; C[n].c.style.transform = `perspective(${(H * 1.87).toFixed(0)}px) translate3d(${(-mx * p.depth * 0.0224 * sway).toFixed(2)}px,${(p.bob[0] * S(t * w) * 0.024 * unit + my * p.depth * 0.015 * sway).toFixed(2)}px,0) rotateX(${(-(b.rx + S(t * w * 0.8) * 0.06 + ly * 0.08)).toFixed(4)}rad) rotateY(${(b.ry + S(t * w * 0.66) * 0.10 + lx * 0.12).toFixed(4)}rad) rotateZ(${(-S(t * w * 0.5) * 0.03).toFixed(4)}rad)`; }
      if (alarm){ const s = SPOT[B.left], q = list[0]; const edge = list[LOGO].x / dpr - 1.044 * box[LOGO].u - sign.offsetWidth / 2 - 3;   // never in front of the logo
        sign.style.transform = `translate(${Math.min(q.x / dpr + s[0] * box[0].u, edge).toFixed(1)}px,${(q.y / dpr - s[1] * box[0].u).toFixed(1)}px)`; } if (alarm !== sign.classList.contains("on")) sign.classList.toggle("on", alarm); }
    // the trial: drawn at full size but unseen, waiting for each picture to be finished. Too slow = never shown
    const g = r.gl, px = new Uint8Array(4);
    const trial = n => new Promise((ok, no) => { const a = [], c = []; let last = 0, t0 = 0; const f = now => { try { g3(now); } catch (e) { no(e); } }, g3 = now => { if (gone) return no(new Error("stopped")); if (document.hidden) last = t0 = 0; else { t0 = t0 || now; if (last) a.push(now - last); last = now; const s = performance.now(); draw(0); g.readPixels(Math.round(box[LOGO].x * dpr), Math.round((H - box[LOGO].y) * dpr), 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); c.push(performance.now() - s); if (g.isContextLost()) return no(new Error("no graphics")); }
      if (a.length < n && now - t0 < 2500 && !(c.length > 4 && median(c) > 50)) requestAnimationFrame(f); else ok({ beat: median(a), cost: median(c), jumps: a.filter(v => v > 40).length }); }; requestAnimationFrame(f); });
    let got = await trial(12); const slow = () => got.beat > 21 || got.cost > 12 || got.jumps > 4, tries = [got], again = async n => tries.push(got = await trial(n)); if (got.cost >= 50 && !force){ go(PLAIN); await again(12); } if (got.cost < 50 || force) await again(45);
    for (let first = true; slow() && !force; first = false){ if (first && got.cost <= 12){ await new Promise(s => setTimeout(s, 1500)); alive(); await again(45); continue; }   // each picture was quick to draw: it was the page that was busy. Once more as it is
      if (got.cost >= 50 || step === STEPS.length - 1) return toFlat(`too slow here: ${got.cost.toFixed(0)} ms to draw, a frame every ${got.beat.toFixed(0)} ms`); if (first) await new Promise(s => setTimeout(s, 1500)); alive(); go(got.cost > 24 ? Math.max(step + 1, PLAIN) : step + 1); await again(45); }
    const base = Math.max(6, got.beat); if (!px[3]) return toFlat("the picture came out empty");
    // the swap: the same picture in the same place, then it starts to move
    hover.hold(); mx = hover.x; my = hover.y; tmx = hover.tx; tmy = hover.ty; draw(0); canvas.style.opacity = "1"; await new Promise(s => setTimeout(s, 480)); alive(); draw(0); solids.forEach(p => p.style.visibility = "hidden"); for (const n of names){ C[n].c.style.visibility = ""; pic(n).style.visibility = "hidden"; shown.push(pic(n)); }
    hero.dataset.mode = "3d"; delete hero.dataset.why;
    // keeps an eye on itself: twice in a row too slow = one step lighter, then flat. Half a minute without trouble = back up, twice at most: something else may have kept the computer busy
    let seen = true, last = 0, drawn = 0, win = [], bad = 0, warm = 0, mark = 0, good = 0, back = 2; const best = step; const need = () => seen && !document.hidden && !gone;
    function frame(now){ raf = 0; if (!need()){ last = drawn = 0; win = []; return; } raf = requestAnimationFrame(frame); if (last){ win.push(now - last); warm += now - last; } last = now;
      const every = phone && !turn.on ? 31 : base < 12 ? 11 : 0; if (drawn && now - drawn < every) return; try { if (D !== (devicePixelRatio || 1)) measure(); draw(drawn ? Math.min(0.1, (now - drawn) / 1000) : 0); } catch (e) { return toFlat("error: " + (e && e.message || e)); } drawn = now;
      if (warm - mark > 2000 && win.length > 8){ mark = warm; const m = median(win); win = []; if (warm > 3000 && !force){ const late = m > Math.max(24, base * 1.5); bad = late ? bad + 1 : 0; good = late ? 0 : good + 1; if (bad > 1){ bad = 0; if (step < STEPS.length - 1) go(step + 1); else toFlat("got too slow: " + m.toFixed(0) + " ms a frame"); } else if (good > 14 && step > best && back > 0){ back--; good = 0; go(step - 1); } } } }
    const kick = () => { if (!raf && need()) raf = requestAnimationFrame(frame); };
    watch.push(new ResizeObserver(() => { if (gone) return; measure(); draw(0); }), new IntersectionObserver(e => { seen = e[0].isIntersecting; kick(); })); watch[0].observe(stage); watch[1].observe(hero); on(document, "visibilitychange", kick);
    // look round with the mouse; take the logo and turn it, let go and it settles back to face you
    if (!phone) on(window, "pointermove", e => { tmx = e.clientX / innerWidth * 2 - 1; tmy = e.clientY / innerHeight * 2 - 1; }, { passive: true });
    const over = e => { const s = stage.getBoundingClientRect(), b = box[LOGO]; return Math.hypot(e.clientX - s.left - b.x, e.clientY - s.top - b.y) < b.u * 1.05 && !e.target.closest("a,button,h1"); }; hero.style.touchAction = "pan-y pinch-zoom"; let ask = null;
    const grab = e => { Object.assign(turn, { on: true, x: e.clientX, y: e.clientY, vx: 0, vy: 0 }); hero.setPointerCapture(e.pointerId); hero.style.cursor = "grabbing"; };
    on(hero, "pointerdown", e => { if (!over(e)) return; if (e.pointerType === "touch") ask = [e.clientX, e.clientY]; else { grab(e); e.preventDefault(); } });
    // a finger going up or down scrolls the page as usual; going sideways it takes the logo
    on(hero, "pointermove", e => { if (ask){ const a = Math.abs(e.clientX - ask[0]), b = Math.abs(e.clientY - ask[1]); if (a + b < 8) return; ask = null; if (a > b) grab(e); return; } if (e.pointerType === "touch" && !turn.on) return; if (!turn.on){ hero.style.cursor = over(e) ? "grab" : ""; return; } turn.vy = (e.clientX - turn.x) * 0.011; turn.vx = (e.clientY - turn.y) * 0.011; turn.ry += turn.vy; turn.rx += turn.vx; turn.x = e.clientX; turn.y = e.clientY; });
    const drop = () => { ask = null; turn.on = false; hero.style.cursor = ""; }; on(hero, "pointerup", drop); on(hero, "pointercancel", drop); kick();
    return { toFlat, draw, gl: r.gl, state: () => ({ base, dpr, fine: r.fine, step, size: r.size, t, turn, tries }), jump: s => { t = s; ease = 1; } };   // for tests
  } catch (e){ if (!gone) toFlat("error: " + (e && e.message || e)); }
}
