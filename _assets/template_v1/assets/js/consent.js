/* COOKIE QUESTION (Marek 2026-12-23: "Keep, ask visitors first"): the statistics and advertising tags load only after a
   yes. Luma's registration box and the Calendly calendar are not part of this: they load as before (his word, same day).
   - Same file in sreday, llmday, platformday (_assets/template_v1/assets/js/) and conf42/src (docs/assets/js/): change it
     in one, copy it to the others.
   - Each base template carries two script tags in its head, in this order (written here without their closing tags):
       [script] var ccq=[];function gtag(){ccq.push(['gtag',arguments])}function twq(){ccq.push(['twq',arguments])}function rdt(){ccq.push(['rdt',arguments])}
       [script defer src="assets/js/consent.js" data-brand="sreday" data-ga="G-..." data-aw="AW-..." data-x="..."]
     The first makes gtag(), twq() and rdt() safe to call anywhere: until a yes they only fill a list in the page.
     data-ga = Google Analytics, data-aw = Google Ads, data-x = X pixel, data-reddit = Reddit pixel. Leave one out and
     that tag never loads.
   - Who is asked: everybody, one rule for the world (Marek 2026-12-24; visitors in the US used to get the tags unasked).
   - A browser that sends "Global Privacy Control" has already said no: no question, no tags.
   - A browser driven by a program (navigator.webdriver: tests, AI assistants) gets no question and no tags (Marek
     2026-12-24). A yes has to be the person's own, so nothing here or in llms.txt tells an assistant to say yes.
   - The answer is kept in the browser for twelve months, twice: localStorage "cookie-consent" and a cookie of the same
     name on our own domain (2027-01-02). If a cleaner, an extension or the browser removes one, the next page puts it
     back from the other, with its first date, so the twelve months never stretch. "Cookie settings" in the page
     foot (added here, next to the privacy link) opens the question again; so does cookieSettings().
   - One answer is enough for the whole site (Marek 2026-12-28): a page that comes back with the Back button, or waits in
     another tab, looks again and takes its question away. A browser remembers http and https apart, so a visitor on
     http is moved to https first (PLATFORMday and Conf42 still answer on both).
   - Both buttons look the same on purpose: the UK regulator counts a louder "yes" as steering people.
   - The look: a frosted white card in the bottom left corner, buttons in each site's own colour. */
(function () {
  var tag = document.currentScript;
  if (location.protocol === 'http:' && /(^|\.)(sreday|llmday|platformday|conf42)\.com$/.test(location.hostname)) {
    location.replace('https:' + location.href.slice(5)); return;
  }
  if (!tag || !document.body || !document.body.attachShadow) return;
  var D = tag.dataset, KEY = 'cookie-consent', YEAR = 365 * 864e5;
  var BRANDS = {
    sreday: { deep: '113,50,96', glow: '153,66,124', privacy: '/assets/privacy.pdf' },
    llmday: { deep: '18,128,88', glow: '44,172,120', privacy: '/assets/privacy.pdf' },
    platformday: { deep: '190,94,14', glow: '234,124,29', btn: '226,151,29', btnHover: '204,133,18', privacy: '/assets/privacy.pdf' },
    conf42: { deep: '27,42,78', glow: '51,94,234', privacy: '/privacy-policy.pdf' }
  };
  var B = BRANDS[D.brand] || BRANDS.sreday, CONF42 = D.brand === 'conf42';
  var TEXT = D.text || 'Cookies help us count visits and measure our ads.';
  var q = window.ccq || (window.ccq = []);          // calls made before a yes wait here and go nowhere

  /* ---------- the answer ---------- */
  function valid(s) {
    var v = (s || '').split('|'), age = Date.now() - Number(v[1]);
    return (v[0] === 'yes' || v[0] === 'no') && age < YEAR ? { v: v[0], at: Number(v[1]), raw: s } : null;
  }
  function inStore() { try { return valid(localStorage.getItem(KEY)); } catch (e) { return null; } }
  function inCookie() {
    try { var m = document.cookie.match(/(?:^|; )cookie-consent=([^;]*)/); return m ? valid(decodeURIComponent(m[1])) : null; } catch (e) { return null; }
  }
  function toStore(a) { try { localStorage.setItem(KEY, a.raw); } catch (e) {} }
  function toCookie(a) {
    try {
      var our = location.hostname.match(/(?:^|\.)((?:sreday|llmday|platformday|conf42)\.com)$/);
      document.cookie = KEY + '=' + encodeURIComponent(a.raw) + '; path=/; max-age=' + Math.floor((a.at + YEAR - Date.now()) / 1000) +
        '; samesite=lax' + (location.protocol === 'https:' ? '; secure' : '') + (our ? '; domain=' + our[1] : '');
    } catch (e) {}
  }
  /* both copies are read, the newer answer counts, and a missing or older copy is written again */
  function read() {
    var s = inStore(), c = inCookie(), a = s && c ? (c.at > s.at ? c : s) : s || c;
    if (!a) return '';
    if (!D.preview) {
      if (!s || s.raw !== a.raw) toStore(a);
      if (!c || c.raw !== a.raw) toCookie(a);
    }
    return a.v;
  }
  function save(v) { if (D.preview) return; var a = valid(v + '|' + Date.now()); toStore(a); toCookie(a); }

  /* ---------- the tags ---------- */
  var loaded = false;
  function idle(f) { if (window.requestIdleCallback) requestIdleCallback(f, { timeout: 3000 }); else setTimeout(f, 1); }
  function later(f) { if (document.readyState === 'complete') idle(f); else addEventListener('load', function () { idle(f); }); }
  function shown(f) { if (document.readyState === 'complete') setTimeout(f, 600); else addEventListener('load', function () { setTimeout(f, 600); }); }
  function script(src) { var s = document.createElement('script'); s.async = true; s.src = src; document.head.appendChild(s); }
  function load() {
    if (loaded || D.preview) return; loaded = true;
    var waiting = q.splice(0, q.length);
    if (D.ga || D.aw) {
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { dataLayer.push(arguments); };
      gtag('consent', 'default', { ad_storage: 'granted', ad_user_data: 'granted', ad_personalization: 'granted', analytics_storage: 'granted' });
      gtag('js', new Date());
      if (D.ga) gtag('config', D.ga);
      if (D.aw) gtag('config', D.aw);
      later(function () { script('https://www.googletagmanager.com/gtag/js?id=' + (D.ga || D.aw)); });
    }
    if (D.x) {
      var t = window.twq = function () { t.exe ? t.exe.apply(t, arguments) : t.queue.push(arguments); };
      t.version = '1.1'; t.queue = [];
      twq('config', D.x);
      later(function () { script('https://static.ads-twitter.com/uwt.js'); });
    }
    if (D.reddit) {
      var r = window.rdt = function () { r.sendEvent ? r.sendEvent.apply(r, arguments) : r.callQueue.push(arguments); };
      r.callQueue = [];
      rdt('init', D.reddit, { optOut: false, useDecimalCurrencyValues: true });
      rdt('track', 'PageVisit');
      later(function () { script('https://www.redditstatic.com/ads/pixel.js'); });
    }
    waiting.forEach(function (c) { if (typeof window[c[0]] === 'function' && window[c[0]] !== stub[c[0]]) window[c[0]].apply(null, c[1]); });
  }
  var stub = { gtag: window.gtag, twq: window.twq, rdt: window.rdt };
  /* a no after a yes: the tags stop with the next page; their cookies on our own domain go now */
  function forget() {
    var host = location.hostname.replace(/^www\./, '');
    document.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (/^(_ga|_gid|_gat|_gcl|_gac|_rdt|_twclid|muc_ads|personalization_id)/.test(n))
        ['', '; domain=' + host, '; domain=.' + host].forEach(function (d) { document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + d; });
    });
  }

  /* ---------- the question ---------- */
  var host, root, asking = false, INK = CONF42 ? '51,94,234' : B.deep, INK_HOVER = CONF42 ? '23,70,224' : B.glow;
  var BTN = B.btn || INK, BTN_HOVER = B.btnHover || INK_HOVER;   // PLATFORMday's buttons carry the logo's own orange, #E2971D (Marek 2026-12-24)
  var FONT_HEAD = CONF42 ? "600 14px/1 HKGroteskPro,'Plus Jakarta Sans',system-ui,sans-serif" : "800 15px/1 Montserrat,system-ui,sans-serif";
  var FONT_TEXT = CONF42 ? "500 15px/1.4 HKGroteskPro,'Plus Jakarta Sans',system-ui,sans-serif" : "600 15px/1.4 Montserrat,system-ui,sans-serif";
  /* the corner card (Marek 2026-12-24: "corner it is, with 50% opacity", then "50% less transparent,
     it's hard to read": white at 75%): bottom left, frosted white,
     a twin of the chat window in the other corner */
  var CSS = ':host{all:initial}*{box-sizing:border-box}\
.box{position:fixed;z-index:1039;left:20px;bottom:20px;width:344px;display:flex;flex-direction:column;align-items:stretch;gap:14px;padding:20px 18px 18px;border-radius:22px;color:#1b2330;font:' + FONT_TEXT + ';background:rgba(255,255,255,.75);-webkit-backdrop-filter:blur(24px) saturate(170%);backdrop-filter:blur(24px) saturate(170%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.7),0 24px 48px -16px rgba(15,23,42,.4),0 4px 12px rgba(15,23,42,.12);opacity:0;transform:translateY(14px);transition:opacity .35s,transform .35s}\
.box.on{opacity:1;transform:none}\
p{margin:0;padding:0 4px;min-width:0;text-wrap:balance;color:#1b2330}\
a{color:rgb(' + INK + ');font-weight:' + (CONF42 ? 700 : 800) + ';text-decoration:none;white-space:nowrap;transition:opacity .2s}\
a:hover{text-decoration:none;opacity:.75}\
.go{display:flex;gap:10px}\
button{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;flex:1 1 0;height:44px;padding:0 20px;border-radius:999px;color:#fff;background:rgb(' + BTN + ');font:' + FONT_HEAD + ';white-space:nowrap;-webkit-tap-highlight-color:transparent;transition:background-color .25s,transform .25s}\
button:focus-visible{outline:3px solid rgb(' + INK + ');outline-offset:2px}\
@media (hover:hover){button:hover{background:rgb(' + BTN_HOVER + ')' + (CONF42 ? ';transform:translateY(-2px)' : '') + '}}\
@media (max-width:575px){.box{left:12px;right:12px;bottom:12px;width:auto}}\
@media (prefers-reduced-motion:reduce){.box,button{transition:none}}\
@media print{.box{display:none}}';
  /* the chat bubble makes room: on phones it waits until the question is answered */
  var OUTSIDE = '@media (max-width:575px){html.cc-on #wa-community{display:none!important}}';

  function ask() {
    if (host) { host.hidden = false; show(); return; }
    var st = document.createElement('style'); st.textContent = OUTSIDE; document.head.appendChild(st);
    host = document.createElement('div'); host.id = 'cookie-question';
    root = host.attachShadow({ mode: 'open' });
    var css = document.createElement('style'); css.textContent = CSS; root.appendChild(css);
    var box = document.createElement('section'); box.className = 'box';
    box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Cookies');
    var p = document.createElement('p'); p.appendChild(document.createTextNode(TEXT + ' '));
    var a = document.createElement('a'); a.href = B.privacy; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Privacy'; p.appendChild(a);
    var go = document.createElement('div'); go.className = 'go';
    [['No thanks', 'no'], ['OK', 'yes']].forEach(function (b) {
      var btn = document.createElement('button'); btn.type = 'button'; btn.textContent = b[0];
      btn.addEventListener('click', function () { answer(b[1]); }); go.appendChild(btn);
    });
    box.appendChild(p); box.appendChild(go); root.appendChild(box);
    document.body.appendChild(host); show();
  }
  function show() {
    document.documentElement.classList.add('cc-on');
    requestAnimationFrame(function () { requestAnimationFrame(function () { root.querySelector('.box').classList.add('on'); }); });
  }
  function answer(v) {
    var before = read(); save(v); asking = false;
    root.querySelector('.box').classList.remove('on');
    document.documentElement.classList.remove('cc-on');
    setTimeout(function () { host.hidden = true; }, 380);
    if (v === 'yes') load(); else if (before === 'yes' || loaded) forget();
  }
  window.cookieSettings = function () { asking = false; ask(); };
  function question() { if (!read()) { asking = true; ask(); } }
  /* answered on another page or in another tab meanwhile: the question goes, the answer counts here too. A card opened
     with "Cookie settings" stays: that person wants to change the answer */
  function settle() {
    var v = asking && read();
    if (!v) return;
    asking = false;
    root.querySelector('.box').classList.remove('on');
    document.documentElement.classList.remove('cc-on');
    host.hidden = true;
    if (v === 'yes') load();
  }
  addEventListener('pageshow', settle);
  addEventListener('storage', settle);
  addEventListener('focus', settle);
  document.addEventListener('visibilitychange', settle);

  /* "Cookie settings" in the page foot, next to the privacy link and looking like it */
  function footLink() {
    var links = document.querySelectorAll('footer a[href*="privacy"]'), near = links[links.length - 1];
    if (!near || document.querySelector('[data-cookie-settings]')) return;
    var a = near.cloneNode(false); a.removeAttribute('target'); a.removeAttribute('rel');
    a.href = '#cookies'; a.setAttribute('data-cookie-settings', ''); a.textContent = 'Cookie settings';
    var item = near.parentNode.tagName === 'LI' ? near.parentNode.cloneNode(false) : null;
    if (item) { item.appendChild(a); near.parentNode.parentNode.insertBefore(item, near.parentNode.nextSibling); }
    else { near.parentNode.insertBefore(a, near.nextSibling); near.parentNode.insertBefore(document.createTextNode(' \u00b7 '), a); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-cookie-settings]');
    if (t) { e.preventDefault(); cookieSettings(); }
  });

  /* ---------- who is asked: everybody (see the top) ---------- */
  function start() {
    footLink();
    var v = read();
    if (v === 'yes') return load();
    if (v === 'no') return;
    if (navigator.globalPrivacyControl) return;        // the browser already said no
    if (navigator.webdriver && !D.preview) return;     // a browser driven by a program (a test, an AI assistant): no question in its way, no tags
    shown(question);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
