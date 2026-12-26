/* Home header: what the terminal, the chart, the meter (a ring, or LLMday's usage bar) and the pill say, per brand, and how they are drawn on ordinary canvases.
   Shared by both moving versions: the 3D one (stage3d.js) and the flat one at the bottom of this file, which needs no 3D at all. */

const TAU = Math.PI * 2, hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), css = (h, a) => `rgba(${hex(h)},${a})`;

/* ---------------- the three brands ---------------- */
const OK = "\u2713";
export const BRANDS = {
  sreday: {
    a: "#5fb8e6", b: "#c46aa0", red: "#EC645E", rimL: "#e73830", rimR: "#098dcf", rim: [9, 7], ground: "#4a1018",
    pillow: { glow: 0.33, base: null, sheen: 1, toe: 0.45 }, ink: { color: "#fbfbfc", metal: 0.55, rough: 0.22, emit: 0.62 },
    pill: "200 OK", ring: { unit: "% SLO", rest: 99.93, low: 99.71, from: 99.5, to: 100, swing: 0.05, digits: 2 },
    chart: { name: "p99 latency", unit: " ms", limit: "SLO 400 ms", at: 400, max: 1000, base: 150, noise: 70, spike: 640, spikeNoise: 220 },
    left: "servers", right: "database",
    cmds: [["kubectl get pods -n payments", "12/12 Running"], ["kubectl top nodes", "cpu 41%   mem 58%"], ["kubectl rollout status deploy/api", "successfully rolled out"],
      ["kubectl get events -A | tail -5", "No resources found"], ["terraform plan -out=tfplan", "3 to add, 1 to change, 0 to destroy"], ["helm upgrade gateway ./chart", "Release gateway upgraded"],
      ["curl -sI https://api/healthz", "HTTP/2 200"], ["dig +short api.internal", "10.42.7.19"], ["uptime", "up 412 days, load 0.42"], ["df -h /var/lib/etcd", "38% used"],
      ["systemctl status nginx", "active (running)"], ["promtool check rules alerts.yml", "SUCCESS: 42 rules found"], ["redis-cli --latency", "avg 0.31 ms"],
      ["pg_isready -h pg-primary", "accepting connections"], ["etcdctl endpoint health", "healthy, took 2.1ms"], ["argocd app sync checkout", "Synced   Healthy"],
      ["istioctl analyze -n payments", "No validation issues found"], ["vault status | grep Sealed", "Sealed   false"], ["kubectl drain node-7f3a", "node/node-7f3a drained"],
      ["kubectl uncordon node-7f3a", "node/node-7f3a uncordoned"], ["kubectl get hpa -n catalog", "search-api  6/40  cpu 48%"], ["kubectl logs deploy/api --tail=1", "level=info msg=ready"],
      ["stern checkout --since 1m", "order accepted id=8841207"], ["mtr -rc 10 edge-lb-3", "0.0% loss   avg 1.8 ms"], ["certbot certificates | grep Expiry", "Expiry Date: 2027-03-18 (VALID)"],
      ["ansible all -m ping", "24 hosts   SUCCESS"], ["nomad job status reindex", "Status = running"], ["docker ps -q | wc -l", "18"], ["aws s3 ls s3://backups | tail -1", "2026-12-22  ledger.dump"],
      ["gcloud run services list", "gateway   READY"], ["vegeta report results.bin", "p99 187ms   100%"], ["k6 run smoke.js", "checks 100%   p95 142ms"], ["git log --oneline -1", "4f2a9c1 fix flaky healthcheck"],
      ["make test", "ok   312 passed"], ["terraform apply tfplan", "Apply complete!"], ["kubectl rollout undo deploy/search", "rolled back"], ["tail -1 /var/log/deploy.log", "deploy finished in 94s"],
      ["crontab -l | grep backup", "0 3 * * * /opt/backup.sh"], ["./deploy.sh --on-friday", OK + " nothing broke"]],
  },
  llmday: {
    a: "#5fd6a2", b: "#098dcf", red: "#EC645E", rimL: "#098dcf", rimR: "#ffc107", rim: [8, 6],
    pillow: { glow: 0.1, base: "#161e20", sheen: 1.1, toe: 0.9 }, key: "#e9f6f6", sky: "#9fc4e6", ground: "#4a3a10", ink: { color: "#249a68", metal: 0.6, rough: 0.34, emit: 0.66 },
    says: [["MCP failed", "red", 7], ["Reconnecting\u2026", "#ffc107", 3], ["MCP connected", "a", 5]], wide: 1000, bar: { name: "Context", full: "Compacting\u2026", done: "#d97757", left: "#3a3a3a" },
    chart: { name: "RAM used", unit: "% of 64 GB", limit: "out of memory", at: 98, line: 100, min: 60, max: 100, top: 99.4, base: 91, noise: 6, spike: 98.8, spikeNoise: 0.8 },
    left: "chip", right: "network",
    cmds: [["ollama ps", "qwen3:32b   100% GPU"], ["python eval.py --suite regression", "48/50 passed"], ["curl -s localhost:8000/health", "HTTP/1.1 200 OK"],
      ["python rag.py \"refund policy\"", "3 chunks, top score 0.87"], ["nvidia-smi -q -d TEMPERATURE", "GPU Current Temp : 61 C"], ["./agent.py --task triage", "4 tool calls, done in 11 s"],
      ["python bench.py --concurrency 64", "2,310 tokens/s"], ["git diff --stat prompts/", "1 file changed, 2 insertions(+)"], ["promptfoo eval", "120 passed, 0 failed"],
      ["python quantize.py --bits 4", "18.4 GB -> 5.1 GB"], ["hf download google/gemma-3-27b-it", "Download complete"], ["python train.py --lora", "step 1200   loss 0.412"],
      ["psql -c 'select count(*) from docs'", "1204551"], ["./count_tokens.py prompt.md", "1,842 tokens"], ["python guard.py < input.txt", "prompt injection: blocked"],
      ["mlflow ui", "Listening at: 127.0.0.1:5000"], ["docker compose up -d vector-db", "Container vector-db  Started"], ["python embed.py docs/", "4,096 chunks embedded"],
      ["./agent.py --task \"book travel\"", "waiting for a human yes"], ["pytest tests/test_tools.py", "37 passed in 4.2s"], ["python judge.py --pairs 200", "agreement with people: 91%"],
      ["dvc push", "12 files pushed"], ["python trace.py --last", "7 spans, 2 retries, 9.4 s"], ["wc -w system_prompt.md", "4096 system_prompt.md"],
      ["./ask.sh \"are you sure?\"", "You're absolutely right!"], ["make evals", "ok   120 passed"], ["./deploy_agent.sh --no-human", OK + " asked a human anyway"]],
  },
  platformday: {
    a: "#ffc061", b: "#e2971d", red: "#ff5a4d", rimL: "#e73830", rimR: "#ffc107", rim: [9, 6], ringEnd: "#ffc061",
    pillow: { glow: 0.1, base: "#211d19", sheen: 1.1, toe: 0.9 }, sky: "#ffe0b8", ground: "#4a1810", ink: { color: "#e2971d", metal: 0.6, rough: 0.34, emit: 0.68 },
    says: [["OutOfSync", "red", 7], ["Syncing\u2026", "#ffc107", 3], ["Synced", "#5fd6a2", 5]], ring: { unit: "% migrated", rest: 90, low: 88.4, from: 0, to: 100, swing: 0.4, digits: 1 },
    chart: { name: "lines of YAML", unit: "", limit: "still readable", grow: 48213 },
    left: "containers", right: "layers",
    cmds: [["./new-service.sh payments", "repo, pipeline, dashboard: ready"], ["git push origin main", "pipeline #4821 started"], ["gh run watch", OK + " build  " + OK + " test  " + OK + " deploy"],
      ["argocd app sync payments", "Synced   Healthy"], ["kubectl create ns team-checkout", "namespace/team-checkout created"], ["tofu apply", "Apply complete! 3 added"],
      ["helm install search ./golden-path", "STATUS: deployed"], ["opa test policies/", "PASS: 42/42"], ["trivy image api:1.4", "Total: 0 (HIGH: 0, CRITICAL: 0)"],
      ["kubectl get managed", "bucket/assets   READY True"], ["flux get kustomizations", "apps   True   Applied"], ["time make dev", "real   0m41s"],
      ["conftest test deploy.yaml", "12 tests, 12 passed"], ["docker build -t api:1.5 .", "exporting to image   done"], ["cosign verify api:1.5", "Verified OK"],
      ["kubectl get pods -n portal", "9/9 Running"], ["devcontainer up", "outcome: success"], ["kyverno test .", "18 tests passed, 0 failed"],
      ["terraform fmt -check -recursive", "nothing to change"], ["./preview.sh pr-218", "live at pr-218.preview"], ["kubectl get quota -n team-checkout", "cpu 12/40   mem 38/96Gi"],
      ["./onboard.sh new-hire", "first change merged in 3 h"], ["mise install", "all tools up to date"], ["vault token renew", "renewable   true"],
      ["cat TICKET-4512", "closed: now self-service"], ["./deploy.sh --by-yourself", OK + " no ticket needed"]],
  },
};

/* ---------------- the four cards ---------------- */
const MONO = "ui-monospace, Consolas, Menlo, monospace", SANS = "Montserrat, Arial, sans-serif";
export const CARD = { terminal: [651, 420], chart: [630, 420], ring: [420, 420], bar: [900, 150], pill: [780, 200] };
const glass = (x, w, h, r) => { x.beginPath(); x.roundRect(4, 4, w - 8, h - 8, r); x.fillStyle = "rgba(8,7,22,.88)"; x.fill(); x.lineWidth = 3; x.strokeStyle = "rgba(255,255,255,.22)"; x.stroke(); };
// PLATFORMday's YAML only ever grows: mostly a few lines, now and then a whole chart
const more = (r, alarm) => Math.round(alarm ? 20 + r * 60 : r < 0.6 ? 0 : r < 0.9 ? r * 8 : 30 + r * 20);
// a quiet stretch to start from, the same on every visit so that it matches the flat picture
function calm(G){ const v = []; if (G.grow){ let s = 7, y = G.grow; for (let k = 0; k < 48; k++){ v.unshift(y); s = s * 48271 % 2147483647; y -= more(s / 2147483647, 0); } return v; } let s = 7, y = G.base + G.noise * 0.5; for (let k = 0; k < 48; k++){ s = s * 48271 % 2147483647; const r = s / 2147483647; s = s * 48271 % 2147483647; y += (G.base + r * G.noise - y) * 0.3 + (s / 2147483647 - 0.5) * G.noise * 0.65; v.push(y); } return v; }
// how full LLMday's context window is, in step with the alert: nearly full when it comes, then compacted, and filling up again. 71% at the start, as in the still picture
function used(t){ const s = ((t - ALERT.first) % ALERT.every + ALERT.every) % ALERT.every, k = Math.min(1, Math.max(0, (s - 9) / 1.4)); return s < 8 ? [86.5 + s * 1.3, 0] : s < 11 ? [96.9 - 60.9 * k * k * (3 - 2 * k), 1] : [36 + (s - 11) * 1.03, 0]; }
export function cards(B){
  const term = { rows: [], i: 2, typed: 0, phase: "type", next: 0.6, blink: 1, dirty: true }; B.cmds.slice(0, 2).forEach(([c, o]) => term.rows.push(["$ " + c, 0], [o, 1]));
  const G = B.chart, graph = { v: calm(G), next: 0.4, dirty: true }, slo = { v: B.ring ? B.ring.rest : 0, shown: "" }, ctx = { v: used(0)[0], full: 0, shown: 0 };
  const says = { i: 0 }; if (B.wide) CARD.pill = [B.wide, 200];   // LLMday's pill says three things in turn, the longest needs a wider card (--a in stage.css)
  const DIM = "#c9c9cf";
  const draw = {
    terminal(x){ const [w, h] = CARD.terminal, COLS = 36, LH = 35; x.clearRect(0, 0, w, h); glass(x, w, h, 34); [B.red, B.b, B.a].forEach((c, k) => { x.beginPath(); x.arc(46 + k * 34, 46, 9, 0, 7); x.fillStyle = css(c, 0.85); x.fill(); });
      x.font = "600 27px " + MONO; x.textBaseline = "middle"; const lines = [], wrap = (s, c) => { for (let k = 0; k < s.length; k += COLS) lines.push([s.slice(k, k + COLS), c]); }; term.rows.forEach(([s, c]) => wrap(s, c));
      if (term.typed >= 0) wrap("$ " + B.cmds[term.i][0].slice(0, term.typed) + (term.blink ? "\u2588" : " "), 0); lines.slice(-9).forEach(([s, c], k) => { x.fillStyle = c ? css(B.a, 0.82) : DIM; x.fillText(s, 36, 100 + k * LH); }); },
    chart(x){ const [w, h] = CARD.chart, v = graph.v, now = v[v.length - 1], hot = G.grow ? graph.hot : now > G.at, X0 = 44, X1 = w - 44, Y0 = 118, Y1 = h - 48, M = G.min || 0, yy = q => G.grow ? Y1 - (0.38 + 0.56 * (q - v[0]) / Math.max(1, now - v[0])) * (Y1 - Y0) : Y1 - (Math.min(q, G.max) - M) / (G.max - M) * (Y1 - Y0), lim = G.grow ? Y1 - 0.14 * (Y1 - Y0) : yy(G.line || G.at); x.clearRect(0, 0, w, h); glass(x, w, h, 34);
      x.textBaseline = "alphabetic"; x.textAlign = "left"; x.font = "700 30px " + SANS; x.fillStyle = "rgba(255,255,255,.6)"; x.fillText(G.name, X0, 70); x.textAlign = "right"; x.font = "800 40px " + SANS; x.fillStyle = hot ? B.red : "#e4e4ea"; x.fillText((G.grow ? now.toLocaleString("en-US") : Math.round(now)) + G.unit, X1, 72);
      x.setLineDash([10, 10]); x.lineWidth = 2; x.strokeStyle = css(B.red, 0.5); x.beginPath(); x.moveTo(X0, lim); x.lineTo(X1, lim); x.stroke(); x.setLineDash([]); x.font = "600 21px " + SANS; x.fillStyle = css(B.red, 0.85); x.fillText(G.limit, X1, lim - 9);
      x.beginPath(); v.forEach((q, k) => { const px = X0 + k * (X1 - X0) / (v.length - 1); k ? x.lineTo(px, yy(q)) : x.moveTo(px, yy(q)); }); const g = x.createLinearGradient(0, 0, w, 0); g.addColorStop(0, css(B.a, 0.9)); g.addColorStop(1, hot ? B.red : css(B.b, 0.95)); x.lineWidth = 6; x.lineJoin = x.lineCap = "round"; x.strokeStyle = g; x.stroke();
      x.lineTo(X1, Y1); x.lineTo(X0, Y1); x.closePath(); const f = x.createLinearGradient(0, Y0, 0, Y1); f.addColorStop(0, css(B.a, 0.26)); f.addColorStop(1, css(B.a, 0)); x.fillStyle = f; x.fill(); x.beginPath(); x.arc(X1, yy(now), 10, 0, 7); x.fillStyle = hot ? B.red : B.a; x.fill(); },
    ring(x){ const [w, h] = CARD.ring, r = 176, R = B.ring, part = Math.min(1, Math.max(0.02, (slo.v - R.from) / (R.to - R.from))); x.clearRect(0, 0, w, h); x.lineWidth = 32; x.lineCap = "round"; x.beginPath(); x.arc(w / 2, h / 2, r, 0, 7); x.strokeStyle = "rgba(255,255,255,.14)"; x.stroke();
      const g = x.createLinearGradient(0, 0, w, 0); g.addColorStop(0, B.b); g.addColorStop(1, B.ringEnd || B.red); x.beginPath(); x.arc(w / 2, h / 2, r, -TAU / 4, -TAU / 4 + TAU * part); x.strokeStyle = g; x.stroke();
      x.textAlign = "center"; x.textBaseline = "alphabetic"; x.fillStyle = "#fff"; x.font = "800 82px " + SANS; x.fillText(slo.v.toFixed(R.digits), w / 2, h / 2 + 18); x.font = "700 " + (R.unit.length > 6 ? 29 : 34) + "px " + SANS; x.fillStyle = "rgba(255,255,255,.72)"; x.fillText(R.unit, w / 2, h / 2 + 68); },
    // orange for what is used, grey for the rest, the words inside: like a progress bar in the terminal
    bar(x){ const [w, h] = CARD.bar, U = B.bar, box = () => { x.beginPath(); x.roundRect(4, 4, w - 8, h - 8, 26); }; x.clearRect(0, 0, w, h); x.save(); box(); x.clip(); x.fillStyle = U.left; x.fillRect(0, 0, w, h); x.fillStyle = U.done; x.fillRect(0, 0, 4 + (w - 8) * ctx.v / 100, h); x.restore(); box(); x.lineWidth = 4; x.strokeStyle = "rgba(255,255,255,.22)"; x.stroke();
      x.font = "700 80px " + MONO; x.textAlign = "center"; x.textBaseline = "middle"; x.fillStyle = "#fff"; x.fillText(ctx.full ? U.full : U.name + " " + Math.round(ctx.v) + "%", w / 2, h / 2 + 4); },
    pill(x){ const [w, h] = CARD.pill, [say, tint] = B.says ? B.says[says.i] : [B.pill, "a"], col = B[tint] || tint; x.clearRect(0, 0, w, h); x.font = "800 84px " + SANS; const tw = x.measureText(say).width, pw = Math.min(w - 16, tw + 60 + 40 + 2 * 62), x0 = (w - pw) / 2; x.beginPath(); x.roundRect(x0, 8, pw, h - 16, h); x.fillStyle = css(col, 0.16); x.fill(); x.lineWidth = 7; x.strokeStyle = css(col, 0.9); x.stroke();
      x.beginPath(); x.arc(x0 + 62 + 30, h / 2, 30, 0, 7); x.fillStyle = col; x.fill(); x.textBaseline = "middle"; x.fillStyle = "#fff"; x.fillText(say, x0 + 62 + 60 + 32, h / 2 + 6); },
  };
  // t in seconds since the start; says which cards changed
  function step(t, alarm){ const out = [];
    if (t >= term.next){ const [cmd, o] = B.cmds[term.i];
      if (term.phase === "type"){ term.typed++; term.next = t + 0.05 + Math.random() * 0.064; if (term.typed >= cmd.length){ term.phase = "out"; term.next = t + 0.5; } }
      else if (term.phase === "out"){ term.rows.push(["$ " + cmd, 0], [o, 1]); term.rows = term.rows.slice(-8); term.typed = -1; term.phase = "wait"; term.next = t + 2.6; }
      else { term.i = (term.i + 1) % B.cmds.length; term.typed = 0; term.phase = "type"; } term.dirty = true; }
    const b = Math.floor(t * 2 + 1) % 2; if (b !== term.blink){ term.blink = b; if (term.typed >= 0) term.dirty = true; } if (term.dirty){ term.dirty = false; out.push("terminal"); }
    if (t >= graph.next){ graph.next = t + 0.28; const v = graph.v, last = v[v.length - 1]; graph.hot = alarm; const aim = alarm ? G.spike + Math.random() * G.spikeNoise : G.base + Math.random() * G.noise; v.push(G.grow ? last + more(Math.random(), alarm) : Math.min(G.top || Infinity, Math.max(G.base * 0.4, last + (aim - last) * (alarm ? 0.45 : 0.3) + (Math.random() - 0.5) * G.noise * 0.65))); v.shift(); out.push("chart"); }
    if (B.says){ let r = t % B.says.reduce((n, s) => n + s[2], 0), i = 0; while (r >= B.says[i][2]) r -= B.says[i++][2]; if (i !== says.i){ says.i = i; out.push("pill"); } }   // 15 s a round: it has just failed whenever the alert comes
    if (B.bar){ [ctx.v, ctx.full] = used(t); const now = Math.round(ctx.v * 5) + ctx.full * 1000; if (now !== ctx.shown){ ctx.shown = now; out.push("bar"); } return out; }
    const R = B.ring; slo.v += ((alarm ? R.low : R.rest + Math.sin(t * 0.07) * R.swing) - slo.v) * (alarm ? 0.004 : 0.0015); const txt = slo.v.toFixed(R.digits); if (txt !== slo.shown){ slo.shown = txt; out.push("ring"); }
    return out; }
  return { draw, step };
}
export function cardCanvas(name, scale){ const c = document.createElement("canvas"), k = { c, x: c.getContext("2d"), s: 0 }; sized(k, name, scale); return k; }
function sized(k, name, s){ const [w, h] = CARD[name]; k.s = s; k.c.width = Math.round(w * s); k.c.height = Math.round(h * s); k.x.setTransform(k.c.width / w, 0, 0, k.c.height / h, 0, 0); }
// as many pixels as its place on the screen needs, and never fewer than two for each one of the page (a thin line on a turned card would break up into dots): a small card stays sharp and costs less. True = it changed and must be drawn again
export function fit(k, name, width){ const s = Math.min(1.5, Math.max(0.15, width * Math.max(2, Math.min(devicePixelRatio || 1, 3) * 1.1) / CARD[name][0])); if (Math.abs(s - k.s) < k.s * 0.12) return false; sized(k, name, s); return true; }

export const SIGN = '<svg viewBox="0 0 44 40" width="100%" height="100%" aria-hidden="true"><path d="M22 5 40 36H4z" fill="#e5342b" stroke="#e5342b" stroke-width="7" stroke-linejoin="round"/><text x="22" y="34" text-anchor="middle" font-family="Montserrat,Arial,sans-serif" font-weight="900" font-size="25" fill="#fff">!</text></svg>';
export const ALERT = { first: 15, every: 60, lasts: 9 }, SPOT = { servers: [1.3, 0.95], chip: [1.12, 0.92], containers: [1.3, 0.98] };

/* ---------------- the flat show ---------------- */
// the pictures stay pictures: they float (stage.css does that), the cards on them are live, and once a minute the left piece raises an alert. An event page has six city items instead: they only float
export async function live(hero, red, put){   // put = the pieces stay where they are, only what is on them moves
  const tools = !hero.dataset.city, B = BRANDS[hero.dataset.brand], stage = hero.querySelector(".hx-stage"), pic = n => stage.querySelector("img.hx-" + n), less = matchMedia("(prefers-reduced-motion: reduce)"), K = cards(B), C = {}, extra = [], covered = [], off = new AbortController();
  let t = 0, last = 0, timer = 0, seen = true, gone = false, was = false, slow = 0;
  if (tools) await Promise.race([Promise.all(["700 30px Montserrat", "800 40px Montserrat"].map(f => document.fonts.load(f))), new Promise(s => setTimeout(s, 1500))]);
  // back to still pictures, for good
  function stop(){ if (gone) return; gone = true; clearTimeout(timer); off.abort(); eye.disconnect(); stage.classList.remove("hx-float", "hx-alarm", "hx-rest", "hx-stop"); covered.forEach(p => p.style.visibility = ""); extra.forEach(e => e.remove()); hero.removeAttribute("data-live"); }
  const eye = new IntersectionObserver(e => { seen = e[e.length - 1].isIntersecting; stage.classList.toggle("hx-rest", !seen); wake(); });
  for (const n of tools ? ["terminal", "chart", B.bar ? "bar" : "ring", ...B.says ? ["pill"] : []] : []){ const p = pic(n), k = C[n] = cardCanvas(n, 0.01); fit(k, n, p.offsetWidth); K.draw[n](k.x); k.c.className = p.className; k.c.setAttribute("aria-hidden", "true"); p.after(k.c); extra.push(k.c); p.style.visibility = "hidden"; covered.push(p); }
  // the alert: a sign at the corner of the left piece and a picture of it with red lights. Both stand behind the logo
  const lamps = new Image(); lamps.className = "hx-p hx-left hx-red"; lamps.alt = ""; if (tools) lamps.src = red; const sign = document.createElement("span"); sign.className = "hx-alert hx-mark"; sign.innerHTML = SIGN; if (tools){ pic("left").after(lamps, sign); extra.push(lamps, sign); }
  function alert(on){ was = on; stage.classList.toggle("hx-alarm", on); sign.classList.toggle("on", on); }
  function step(dt){ t += dt; if (!tools) return; const since = t - ALERT.first, alarm = since >= 0 && since % ALERT.every < ALERT.lasts; if (alarm !== was) alert(alarm); for (const n of K.step(t, alarm)) K.draw[n](C[n].x); }
  function tick(){ timer = 0; if (gone || !seen || document.hidden){ last = 0; return; } const now = performance.now(); step(last ? Math.min(0.1, (now - last) / 1000) : 0); last = now;
    if (performance.now() - now > 25 && ++slow > 20){ stage.classList.add("hx-stop"); return alert(false); }   // too much for this device: everything stands still from here on
    timer = setTimeout(tick, 33); }
  function wake(){ if (tools && !timer && !gone && slow < 21) tick(); }
  addEventListener("resize", () => { for (const n in C) if (fit(C[n], n, pic(n).offsetWidth)) K.draw[n](C[n].x); }, { signal: off.signal });
  if (!put) stage.classList.add("hx-float"); hero.setAttribute("data-live", "on"); eye.observe(hero); document.addEventListener("visibilitychange", wake, { signal: off.signal }); less.addEventListener("change", () => less.matches && stop(), { signal: off.signal });
  // do the floating pictures run smoothly here? if not, they stop where they are and only the cards go on (30 frames a second is fine: a phone saving its battery)
  const beats = []; let prev = 0; requestAnimationFrame(function look(now){ if (gone) return; if (prev && !document.hidden) beats.push(now - prev); prev = now; if (beats.length < 90) return requestAnimationFrame(look); if (beats.sort((a, b) => a - b)[45] > 40) stage.classList.add("hx-stop"); });
  return { stop, jump: s => { t = s; step(0); }, state: () => ({ t, was, slow, float: stage.classList.contains("hx-float") && !stage.classList.contains("hx-stop") }) };   // for tests
}
