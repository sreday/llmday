/* WHATSAPP COMMUNITY BUBBLE (Marek 2026-12-18): the WhatsApp logo, bottom right; it opens into a small panel where the
   mascots chat (made-up conversations) above one big "Join WhatsApp" button.
   - Same file in sreday, llmday, platformday and conf42/src: change it in one, copy it to the others. The brand comes from
     the tag: <script defer src="assets/js/community.js" data-brand="sreday"></script> at the end of each _base.html.
   - The chats: community-<brand>.js and community-days.js next to this file, loaded when the pointer nears or it opens.
   - Never shown on pages with a noindex robots tag (sponsorship, host, ambassadorship...).
   - Nothing here is a real message: no real people, companies or claims about the group. Keep it that way.
   - Pictures: assets/images/community/<mascot>.png, the same animals as on the Snore cards. */
(function () {
  var tag = document.currentScript;
  if (!tag || !document.body.attachShadow) return;
  var robots = document.querySelector('meta[name="robots"]');
  if (robots && /noindex/i.test(robots.content)) return;

  var JOIN = 'https://chat.whatsapp.com/KS1ce0jAHmNGAiOAoZG6zo';
  var IMG = tag.src.replace(/js\/community\.js.*$/, 'images/community/');
  var V = '?v=5';                                  // raise it when a chat or a picture changes
  var WHO = { m: 'Monkey', l: 'Llama', p: 'Platypus', c: 'Space Corgi' };

  var BRANDS = {
    sreday: { name: 'SREday', me: 'm', color: '#713660' },
    llmday: { name: 'LLMday', me: 'l', color: '#26986A' },
    platformday: { name: 'PLATFORMday', me: 'p', color: '#E2971D' },
    conf42: { name: 'Conf42', me: 'c', color: '#335eea', terms: '/terms-and-conditions.pdf' }
  };
  /* chats for a day or a season, on every site: they only show on their dates, about every second chat.
     where: '' = everyone, or the visitor's region (uk, eu, us), read from the browser's time zone. Nothing is sent anywhere.
     All four animals speak on every site, in even shares (who talks, who opens, who gets the last line). Conf42 has
     its own community-days.js. */
  var now;                                         // today at midnight, set before each pick
  function day(m, d) { return new Date(now.getFullYear(), m - 1, d); }
  function is(weekday) { return now.getDay() === weekday; }
  function from(m1, d1, m2, d2) { return now >= day(m1, d1) && now <= day(m2, d2); }
  function near(date, before, after) { var n = Math.round((now - date) / 864e5); return n >= before && n <= after; }
  function nth(m, weekday, n) { return day(m, 1 + (weekday - day(m, 1).getDay() + 7) % 7 + (n - 1) * 7); }
  function last(m, weekday) { var d = day(m + 1, 0); return day(m, d.getDate() - (d.getDay() - weekday + 7) % 7); }
  function easter() {
    var y = now.getFullYear(), a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - (b >> 2) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30,
      l = (32 + 2 * (b % 4) + 2 * (c >> 2) - h - c % 4) % 7, n = h + l - 7 * Math.floor((a + 11 * h + 22 * l) / 451) + 114;
    return day(Math.floor(n / 31), n % 31 + 1);
  }
  var CALENDAR = [
    { chats: "Mondays", where: '',
      on: function () { return is(1); } },
    { chats: "Fridays", where: '',
      on: function () { return is(5); } },
    { chats: "Weekends", where: '',
      on: function () { return is(6) || is(0); } },
    { chats: "Christmas, December 1-24", where: '',
      on: function () { return from(12, 1, 12, 24); } },
    { chats: "Christmas, December 25-28", where: '',
      on: function () { return from(12, 25, 12, 28); } },
    { chats: "New Year, December 29 - January 5", where: '',
      on: function () { return from(12, 29, 12, 31) || from(1, 1, 1, 5); } },
    { chats: "Valentine's Day, February 14", where: '',
      on: function () { return from(2, 14, 2, 14); } },
    { chats: "Easter, Good Friday to Easter Monday", where: '',
      on: function () { return near(easter(), -2, 1); } },
    { chats: "UK bank holiday weekends in May and August", where: 'uk',
      on: function () { return near(nth(5, 1, 1), -3, 0) || near(last(5, 1), -3, 0) || near(last(8, 1), -3, 0); } },
    { chats: "Europe, May 1 (from April 29)", where: 'eu',
      on: function () { return from(4, 29, 4, 30) || from(5, 1, 5, 1); } },
    { chats: "Europe, all of August", where: 'eu',
      on: function () { return from(8, 1, 8, 31); } },
    { chats: "Summer holidays, July and August (UK, Europe, US)", where: 'uk eu us',
      on: function () { return from(7, 1, 8, 31); } },
    { chats: "US, Fourth of July (July 2-4)", where: 'us',
      on: function () { return from(7, 2, 7, 4); } },
    { chats: "US, Labor Day weekend", where: 'us',
      on: function () { return near(nth(9, 1, 1), -3, 0); } },
    { chats: "Halloween, October 25-31", where: '',
      on: function () { return from(10, 25, 10, 31); } },
    { chats: "UK, Bonfire Night (November 5)", where: 'uk',
      on: function () { return from(11, 5, 11, 5); } },
    { chats: "US, Thanksgiving week", where: 'us',
      on: function () { return near(nth(11, 4, 4), -3, 0); } },
    { chats: "Black Friday to Cyber Monday", where: 'uk eu us',
      on: function () { return near(nth(11, 4, 4), 1, 4); } }
  ];
  var zone = '';
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  var REGION = /^Europe\/(London|Belfast)$/.test(zone) ? 'uk' : /^Europe\//.test(zone) ? 'eu' :
    /^(US\/|America\/(New_York|Detroit|Kentucky|Louisville|Indiana|Chicago|Menominee|North_Dakota|Denver|Boise|Phoenix|Los_Angeles|Anchorage|Juneau)|Pacific\/Honolulu)/.test(zone) ? 'us' : '';

  var brand = tag.getAttribute('data-brand'), B = BRANDS[brand];
  if (!B) return;

  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  var WA = '<svg viewBox="0 0 448 512" aria-hidden="true"><path fill="currentColor" d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg>';

  var CSS = '\
:host{all:initial;position:fixed;right:20px;bottom:20px;z-index:1040;font-family:Roboto,system-ui,sans-serif;--c:' + B.color + '}\
*{box-sizing:border-box}\
button,a{font:inherit;-webkit-tap-highlight-color:transparent}\
:focus-visible{outline:3px solid #fff;outline-offset:2px;box-shadow:0 0 0 5px var(--c)}\
.go{position:relative;display:block;width:68px;height:68px;padding:0;border:0;border-radius:50%;background:#25d366;color:#fff;cursor:pointer;box-shadow:0 8px 24px rgba(10,16,30,.32);animation:in .6s cubic-bezier(.3,1.6,.5,1) backwards;transition:transform .35s ease-out}\
.go svg{display:block;width:42px;height:42px;margin:auto}\
.go{transform-origin:100% 100%}\
.go:hover{transform:scale(1.1)}\
.go.fly{background:none!important;box-shadow:none!important;outline:0!important;transform:none!important;transition:none!important}\
.go.gone{visibility:hidden}\
.panel{position:absolute;right:0;bottom:0;width:min(350px,calc(100vw - 24px));border-radius:22px;overflow:hidden;background:rgba(255,255,255,.8);-webkit-backdrop-filter:blur(24px) saturate(170%);backdrop-filter:blur(24px) saturate(170%);border:1px solid rgba(255,255,255,.75);transition:box-shadow .3s}\
.panel.on{box-shadow:0 18px 50px rgba(10,16,30,.35)}\
.cover{position:absolute;inset:0;background:#25d366;opacity:0;pointer-events:none}\
.panel:not(.on) .join svg{visibility:hidden}\
.panel[hidden]{display:none}\
.top{display:flex;align-items:center;gap:10px;padding:6px 8px 6px 18px;background:var(--c);color:#fff}\
.top b{display:block;font-size:18px;line-height:1.25;white-space:nowrap}\
.x{margin-left:auto;width:40px;height:40px;border:0;border-radius:50%;background:transparent;color:#fff;font-size:24px;line-height:1;cursor:pointer}\
.x:hover{background:rgba(255,255,255,.2)}\
.chat{height:min(320px,calc(100vh - 250px));min-height:120px;padding:12px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:8px;transition:opacity .35s}\
.chat.out{opacity:0}\
.row{display:flex;align-items:flex-end;gap:7px;transform-origin:0 100%;animation:pop .42s cubic-bezier(.3,1.7,.5,1) both}\
.row.me{flex-direction:row-reverse;transform-origin:100% 100%}\
.row img{width:38px;height:38px;border-radius:50%;flex:none;background:#fff}\
.say{max-width:250px;padding:7px 12px 8px;border-radius:16px 16px 16px 5px;background:#fff;color:#1d2733;font-size:14.5px;line-height:1.35;box-shadow:0 1px 3px rgba(10,16,30,.16);text-wrap:balance}\
.me .say{border-radius:16px 16px 5px 16px;background:var(--c);color:#fff}\
.me .dots u{background:currentColor}\
.say i{display:block;font-style:normal;font-size:12px;font-weight:700;color:#4c5a69}\
.dots{display:flex;gap:4px;padding:5px 1px}\
.dots u{width:7px;height:7px;border-radius:50%;background:#8593a1;animation:dot 1s infinite}\
.dots u:nth-child(2){animation-delay:.15s}.dots u:nth-child(3){animation-delay:.3s}\
.foot{padding:4px 12px 12px;text-align:center}\
.join{display:flex;align-items:center;justify-content:center;gap:9px;min-height:54px;border-radius:999px;background:#0f7d5c;color:#fff;font-size:17px;font-weight:700;text-decoration:none;white-space:nowrap;box-shadow:0 6px 18px rgba(15,125,92,.4);transition:transform .2s,background .2s}\
.join:hover{transform:translateY(-2px);background:#0c6a4e}\
.join svg{width:22px;height:22px}\
.note{margin:9px 0 0;font-size:11.5px;line-height:1.35;color:#3d4a58;white-space:nowrap}\
.note a{color:inherit;font-weight:700;text-decoration:none}\
@keyframes in{from{transform:scale(0) rotate(-40deg)}}\
@keyframes pop{from{opacity:0;transform:scale(.5) translateY(14px)}}\
@keyframes dot{0%,60%,100%{transform:none;opacity:.5}30%{transform:translateY(-5px);opacity:1}}\
@media (max-width:575px){:host{right:12px;bottom:12px}.go{width:60px;height:60px}.go svg{width:37px;height:37px}}\
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.chat{height:auto;min-height:min(320px,calc(100vh - 250px))}}\
@media (max-width:359px){.note{white-space:normal}.join{font-size:16px}}\
@media print{:host{display:none}}';

  function el(name, cls, text) {
    var e = document.createElement(name);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function any(a) { return a[Math.floor(Math.random() * a.length)]; }

  /* the chats, fetched once, when they are about to be needed */
  var told = { seen: [], words: [], special: false, mine: true }, data = {}, waiting = [], asked = false;
  window.waCommunity = function (name, chats) {
    data[name] = chats;
    if (data.days && data[brand]) waiting.splice(0).forEach(function (f) { f(); });
  };
  function load(then) {
    if (data.days && data[brand]) { if (then) then(); return; }
    if (then) waiting.push(then);
    if (asked) return;
    asked = true;
    [brand, 'days'].forEach(function (name) {
      var s = document.createElement('script');
      s.src = tag.src.replace(/community\.js.*$/, 'community-' + name + '.js') + V;
      document.head.appendChild(s);
    });
  }

  /* which chat comes next: none that shares a telling word with the last five, none twice until all were told.
     Kept for the visit (sessionStorage), so a new page does not start over. */
  var KEY = 'wa-chats-3';
  try { told = JSON.parse(sessionStorage.getItem(KEY)) || told; } catch (e) {}
  var PLAIN = ' about after again always because before every everyone everything first going never nobody nothing other people really still their there these thing think those today tomorrow until where which while would should could monkey llama platypus corgi ';
  function words(c) {                              // DNS, GPU, YAML... and every word of five letters or more, without its s
    return (c.join(' ').match(/\b[A-Z]{2,}\b|[A-Za-z]{5,}/g) || []).map(function (w) { return w.toLowerCase().replace(/s$/, ''); })
      .filter(function (w) { return PLAIN.indexOf(' ' + w + ' ') < 0; });
  }
  function pick() {
    now = new Date(); now.setHours(0, 0, 0, 0);
    function fresh(list) { return list.filter(function (c) { return told.seen.indexOf(c[0]) < 0; }); }
    function apart(list) {
      var last = told.words.join(' ').split(' ');
      return list.filter(function (c) { return !words(c).some(function (w) { return last.indexOf(w) >= 0; }); });
    }
    function others(list) { return told.mine ? list.filter(function (c) { return c[0][0] !== B.me; }) : list; }   // the site's own animal never opens two in a row, nor the first
    var today = [];
    CALENDAR.forEach(function (s) { if ((!s.where || s.where.split(' ').indexOf(REGION) >= 0) && s.on()) today = today.concat(data.days[s.chats]); });
    var all = data[brand], usual = others(apart(fresh(all))), special = others(apart(fresh(today)));
    if (!usual.length) { told.seen = told.seen.slice(-30); usual = others(apart(fresh(all))); }   // a new round
    if (!usual.length) usual = others(fresh(all));
    var pickToday = special.length && !told.special && Math.random() < .8, c = any(pickToday ? special : usual);
    told.special = !!pickToday; told.mine = c[0][0] === B.me;
    told.seen.push(c[0]); told.words = told.words.concat(words(c).join(' ')).slice(-5);
    try { sessionStorage.setItem(KEY, JSON.stringify(told)); } catch (e) {}
    return c.map(function (l) { return [l[0], l.slice(2)]; });
  }
  function pic(cls, file) { var f = el('img', cls); f.alt = ''; f.src = IMG + file + V; return f; }

  function start() {
    var host = el('div'); host.id = 'wa-community';
    var root = host.attachShadow({ mode: 'open' });
    var css = el('style'); css.textContent = CSS; root.appendChild(css);

    var panel = el('section', 'panel'); panel.hidden = true; panel.id = 'p';
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'WhatsApp community');
    var top = el('div', 'top'), title = el('div'), x = el('button', 'x', '×');
    title.appendChild(el('b', '', B.name + ' Community'));
    x.type = 'button'; x.setAttribute('aria-label', 'Close');
    top.appendChild(title); top.appendChild(x);
    var chat = el('div', 'chat'); chat.setAttribute('aria-hidden', 'true');
    var foot = el('div', 'foot'), join = el('a', 'join');
    join.href = JOIN; join.target = '_blank'; join.rel = 'noopener';
    join.innerHTML = WA; join.appendChild(el('span', '', 'Join WhatsApp'));
    var note = el('p', 'note', 'Members and the organiser can see your number. '), tc = el('a', '', 'T&C');
    tc.href = B.terms || '/assets/tnc.pdf'; tc.target = '_blank'; note.appendChild(tc);
    foot.appendChild(join); foot.appendChild(note);
    panel.appendChild(top); panel.appendChild(chat); panel.appendChild(foot);
    var cover = el('div', 'cover'); panel.appendChild(cover);

    var go = el('button', 'go');
    go.type = 'button'; go.setAttribute('aria-label', 'WhatsApp community');
    go.setAttribute('aria-expanded', 'false'); go.setAttribute('aria-controls', 'p');
    go.innerHTML = WA;
    root.appendChild(panel); root.appendChild(go);
    document.body.appendChild(host);

    var timer = 0, isOpen = false;
    function later(fn, ms) { clearTimeout(timer); timer = setTimeout(fn, ms); }
    function bubble(who, text) {
      var row = el('div', 'row' + (who === B.me ? ' me' : '')), head = pic('', WHO[who].toLowerCase().replace('space ', '') + '.png'), say = el('div', 'say');
      if (who !== B.me) say.appendChild(el('i', '', WHO[who]));
      if (text) say.appendChild(document.createTextNode(text));
      else { var d = el('span', 'dots'); d.innerHTML = '<u></u><u></u><u></u>'; say.appendChild(d); }
      row.appendChild(head); row.appendChild(say); chat.appendChild(row);
      /* a long chat scrolls like a real one: the oldest lines leave whole, never cut in half at the top edge */
      if (!still) while (chat.children.length > 1 && chat.firstChild.offsetTop < chat.offsetTop + 11) chat.removeChild(chat.firstChild);
      return row;
    }
    function next() {
      var lines = pick(), i = 0;
      chat.textContent = ''; chat.classList.remove('out');
      if (still) { lines.forEach(function (l) { bubble(l[0], l[1]); }); later(next, 9000); return; }
      (function line() {
        if (i === lines.length) {
          later(function () { chat.classList.add('out'); later(next, 400); }, 3800);
          return;
        }
        var l = lines[i++], typing = bubble(l[0]);
        later(function () {
          chat.removeChild(typing); bubble(l[0], l[1]);
          later(line, 650 + l[1].length * 22);     // time to read it
        }, 550 + l[1].length * 14);
      })();
    }

    /* the button becomes the chat: the green circle in the corner opens into the panel while its icon flies to the icon of
       the Join button; closing plays the same film backwards, also half way through */
    var moves = [];
    function settle() {
      moves.forEach(function (m) { m.onfinish = null; m.cancel(); }); moves = [];
      panel.hidden = !isOpen; panel.classList.toggle('on', isOpen);
      go.classList.remove('fly'); go.classList.toggle('gone', isOpen);
    }
    function merge() {
      if (still || !panel.animate) { settle(); return; }
      if (moves.length) { moves.forEach(function (m) { m.reverse(); }); return; }
      var icon = go.querySelector('svg'), was = icon.getBoundingClientRect(), size = go.getBoundingClientRect().width;
      go.classList.remove('gone'); go.classList.add('fly');
      panel.hidden = false; panel.classList.remove('on');
      var base = icon.getBoundingClientRect(), goal = join.querySelector('svg').getBoundingClientRect();
      if (!isOpen) { was = base; size = go.offsetWidth; }
      function at(b) {
        return 'translate(' + (b.left + b.width / 2 - base.left - base.width / 2) + 'px,' + (b.top + b.height / 2 - base.top - base.height / 2) + 'px) scale(' + b.width / base.width + ')';
      }
      var how = { duration: isOpen ? 520 : 380, easing: 'cubic-bezier(.5,0,.15,1)', direction: isOpen ? 'normal' : 'reverse', fill: 'both' };
      moves = [
        panel.animate([
          { clipPath: 'inset(' + (panel.offsetHeight - size) + 'px 0px 0px ' + (panel.offsetWidth - size) + 'px round ' + size / 2 + 'px)' },
          { clipPath: 'inset(0px 0px 0px 0px round 22px)' }], how),
        cover.animate([{ opacity: 1 }, { opacity: 1, offset: .25 }, { opacity: 0, offset: .85 }, { opacity: 0 }], how),
        icon.animate([{ transform: at(was) }, { transform: at(goal) }], how),
        join.querySelector('span').animate([{ opacity: 0 }, { opacity: 0, offset: .88 }, { opacity: 1 }], how)   // the label waits for the icon
      ];
      moves[0].onfinish = settle;
    }
    function begin() { load(function () { if (isOpen) next(); }); }   // the chats may still be on their way
    function open(yes) {
      if (yes === isOpen) return;
      isOpen = yes; go.setAttribute('aria-expanded', String(yes));
      merge(); clearTimeout(timer);
      if (yes) { chat.textContent = ''; load(); later(begin, still ? 0 : 380); x.focus({ preventScroll: true }); }
      else go.focus({ preventScroll: true });
    }
    go.addEventListener('pointerenter', function () { load(); });
    go.addEventListener('click', function () { open(!isOpen); });
    x.addEventListener('click', function () { open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });
    document.addEventListener('pointerdown', function (e) { if (isOpen && e.composedPath().indexOf(host) < 0) open(false); });
    document.addEventListener('visibilitychange', function () {   // nothing runs in a hidden tab
      if (!isOpen) return;
      if (document.hidden) clearTimeout(timer); else begin();
    });
  }

  function idle() { (window.requestIdleCallback || setTimeout)(start, { timeout: 2000 }); }
  if (document.readyState === 'complete') idle(); else window.addEventListener('load', idle);
})();
