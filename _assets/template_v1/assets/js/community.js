/* WHATSAPP COMMUNITY BUBBLE (Marek 2026-12-18): round mascot button, bottom right; it opens a small panel where the
   three mascots chat (made-up conversations, labelled "Sample chat") above one big "Join WhatsApp Community" button.
   - Same file in sreday, llmday and platformday: change it in one, copy it to the others. The brand comes from the tag:
     <script defer src="assets/js/community.js" data-brand="sreday"></script> at the end of each _base.html.
   - Never shown on pages with a noindex robots tag (sponsorship, host, ambassadorship...).
   - Nothing here is a real message: no real people, companies or claims about the group. Keep it that way.
   - Pictures and clips: assets/images/community/ (<mascot>.png heads, <brand>.jpg still, <brand>-<n>.mp4 loops). */
(function () {
  var tag = document.currentScript;
  if (!tag || !document.body.attachShadow) return;
  var robots = document.querySelector('meta[name="robots"]');
  if (robots && /noindex/i.test(robots.content)) return;

  var JOIN = 'https://chat.whatsapp.com/KS1ce0jAHmNGAiOAoZG6zo';
  var IMG = tag.src.replace(/js\/community\.js.*$/, 'images/community/');
  var V = '?v=1';                                  // bump when a picture or clip changes
  var WHO = { m: 'Monkey', l: 'Llama', p: 'Platypus' };

  var BRANDS = {
    sreday: { me: 'm', color: '#713660', clips: [], chats: [
      [['l', 'Who restarted prod?'], ['m', 'Define restarted.'], ['p', 'Define prod.'], ['l', 'I miss Friday.'], ['m', 'It is Friday.']],
      [['m', 'The pager went off at 3am.'], ['p', 'What was it?'], ['m', 'An alert saying all alerts are working.'], ['l', 'Well. It was right.']],
      [['p', 'We reached five nines!'], ['m', 'Over a year?'], ['p', 'Over lunch.'], ['l', 'Still counts. Who brought cake?']],
      [['m', 'It was DNS.'], ['l', 'You have not looked yet.'], ['m', 'I do not need to look.'], ['p', 'Looked. It was DNS.'], ['m', '🍌']],
      [['l', 'What is a blameless postmortem?'], ['m', 'We never say who did it.'], ['p', 'We say "a platypus".'], ['l', 'That feels specific.'], ['p', 'It does.']],
      [['p', 'My dashboard is all green.'], ['m', 'Nice!'], ['p', 'I painted it.'], ['m', 'We need to talk about observability.']],
      [['m', 'New rule: no deploys on Friday.'], ['l', 'What about Thursday, 11:58pm?'], ['m', 'You scare me.'], ['l', 'I ship fast.']],
      [['l', 'We have 412 alerts open.'], ['m', 'How many matter?'], ['l', 'Two.'], ['p', 'Which two?'], ['l', 'That is alert 413.']],
      [['p', 'Do we have a runbook for this?'], ['m', 'Yes. Step 1: stay calm.'], ['p', 'And step 2?'], ['m', 'It links to step 1.']],
      [['m', 'I spent my whole error budget.'], ['l', 'On what?'], ['m', 'One config change.'], ['p', 'Was it a good one?'], ['m', 'It was a tab. Not a space.']],
      [['l', 'Can we turn it off and on again?'], ['m', 'It is a distributed system.'], ['l', 'Can we turn them all off and on again?'], ['p', 'Llama for CTO.']],
      [['m', 'We ran a chaos experiment today.'], ['p', 'Planned?'], ['m', 'We are calling it planned.'], ['l', 'Learned a lot?'], ['m', 'So, so much.']]
    ] },
    llmday: { me: 'l', color: '#26986A', clips: [], chats: [
      [['l', 'My agent finished the whole task!'], ['m', 'Which task?'], ['l', 'Not the one I gave it.'], ['p', 'Initiative. I like it.']],
      [['p', 'How big is your context window?'], ['l', 'A million tokens.'], ['p', 'And what did I ask you yesterday?'], ['l', 'Who are you?']],
      [['m', 'Is it production ready?'], ['l', 'It works in the demo.'], ['m', 'Is it production ready?'], ['l', 'It is a very good demo.']],
      [['l', 'I wrote the perfect prompt.'], ['p', 'Show me!'], ['l', '"Please."'], ['m', 'And it works?'], ['l', 'Better than the 4-page one.']],
      [['m', 'Why is the GPU bill so high?'], ['l', 'We are learning.'], ['m', 'We, or the model?'], ['l', 'Mostly the bill.']],
      [['p', 'Did you write any evals?'], ['l', 'I looked at it and nodded.'], ['p', 'So, vibes.'], ['l', 'Two nods. That is a benchmark.']],
      [['l', 'Our RAG found the right document!'], ['m', 'And the answer?'], ['l', 'From a different document.'], ['p', 'So close.']],
      [['m', 'The bot told a customer we sell boats.'], ['l', 'Do we?'], ['m', 'No.'], ['p', 'Is there demand?'], ['m', 'Three orders so far.']],
      [['l', 'I set the temperature to 2.'], ['p', 'How is it going?'], ['l', 'Purple. Seventeen. Alpaca.'], ['m', 'Put it back.']],
      [['p', 'Fine-tune or prompt?'], ['l', 'Prompt first.'], ['p', 'And then?'], ['l', 'A longer prompt.'], ['m', 'And then?'], ['l', 'Cry. Then fine-tune.']],
      [['m', 'Are you an AI?'], ['l', 'I am a llama.'], ['m', 'That does not answer it.'], ['l', 'It really does not, no.']],
      [['l', 'I gave the agent access to my calendar.'], ['p', 'Brave. And?'], ['l', 'It declined my holiday.'], ['m', 'Did it say why?'], ['l', 'Conflicts with work.']]
    ] },
    platformday: { me: 'p', color: '#E2971D', clips: [], chats: [
      [['p', 'We built a golden path!'], ['m', 'Is anyone on it?'], ['p', 'Two people. One is lost.'], ['l', 'Still counts as traffic.']],
      [['l', 'How do I get a new database?'], ['p', 'One click!'], ['l', 'Which one?'], ['p', 'After the form, the ticket and the meeting.']],
      [['p', 'Our portal has everything.'], ['m', 'Where are the docs?'], ['p', 'Everything else.'], ['l', 'I will ask in the chat then.']],
      [['m', 'What is a platform, really?'], ['p', 'Part duck, part beaver.'], ['m', 'That is a platypus.'], ['p', 'It works, do not touch it.']],
      [['l', 'I wrote 900 lines of YAML.'], ['p', 'What does it do?'], ['l', 'Deploys one button.'], ['m', 'Is it a nice button?'], ['l', 'It is indented wrong.']],
      [['p', 'Developers are our customers.'], ['m', 'Do they like it?'], ['p', 'They built their own.'], ['l', 'So they are engaged!']],
      [['m', 'How many clusters do we have?'], ['p', 'Officially?'], ['m', 'Oh no.'], ['p', 'Officially, four.']],
      [['l', 'Can I have admin rights?'], ['p', 'No.'], ['l', 'Just for five minutes?'], ['p', 'That is what the last llama said.']],
      [['p', 'Self-service is live!'], ['m', 'What happens if I click it?'], ['p', 'I get a message.'], ['m', 'And then?'], ['p', 'I do it by hand.']],
      [['l', 'Build or buy?'], ['p', 'Yes.'], ['m', 'That is not how it works.'], ['p', 'We bought it. Then we built around it.']],
      [['p', 'I removed a step from onboarding.'], ['l', 'Which one?'], ['p', 'Crying.'], ['m', 'Now that is developer experience.']],
      [['m', 'Who owns this service?'], ['p', 'The catalog says "team".'], ['m', 'Which team?'], ['p', 'Just "team".'], ['l', 'Go team!']]
    ] }
  };
  var B = BRANDS[tag.getAttribute('data-brand')];
  if (!B) return;

  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var net = navigator.connection || {};
  var light = still || net.saveData || /2g/.test(net.effectiveType || '');   // no clips on slow or metered lines

  var WA = '<svg viewBox="0 0 448 512" aria-hidden="true"><path fill="currentColor" d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg>';

  var CSS = '\
:host{all:initial;position:fixed;right:20px;bottom:20px;z-index:1040;font-family:Roboto,system-ui,sans-serif;--c:' + B.color + '}\
*{box-sizing:border-box}\
button,a{font:inherit;-webkit-tap-highlight-color:transparent}\
:focus-visible{outline:3px solid #fff;outline-offset:2px;box-shadow:0 0 0 5px var(--c)}\
.go{position:relative;display:block;width:72px;height:72px;padding:0;border:0;border-radius:50%;background:var(--c);cursor:pointer;box-shadow:0 8px 24px rgba(10,16,30,.32);animation:in .6s cubic-bezier(.3,1.6,.5,1) both;transition:transform .25s cubic-bezier(.3,1.6,.5,1)}\
.go:hover{transform:scale(1.07) rotate(-3deg)}\
.face{display:block;width:100%;height:100%;border-radius:50%;object-fit:cover;border:3px solid #fff}\
.badge{position:absolute;right:-3px;bottom:-3px;width:28px;height:28px;border-radius:50%;background:#25d366;color:#fff;border:2px solid #fff;display:grid;place-items:center}\
.badge svg{width:15px;height:15px}\
.go.hop{animation:hop .9s ease}\
.panel{position:absolute;right:0;bottom:88px;width:min(350px,calc(100vw - 24px));border-radius:22px;overflow:hidden;background:rgba(255,255,255,.8);-webkit-backdrop-filter:blur(24px) saturate(170%);backdrop-filter:blur(24px) saturate(170%);border:1px solid rgba(255,255,255,.75);box-shadow:0 18px 50px rgba(10,16,30,.35);transform-origin:100% 100%;animation:open .35s cubic-bezier(.25,1.35,.5,1) both}\
.panel[hidden]{display:none}\
.top{display:flex;align-items:center;gap:10px;padding:10px 12px;background:var(--c);color:#fff}\
.top .face{width:52px;height:52px;flex:none;border-width:2px}\
.top b{display:block;font-size:16px;line-height:1.25}\
.top small{font-size:12.5px;opacity:.95}\
.x{margin-left:auto;width:40px;height:40px;border:0;border-radius:50%;background:transparent;color:#fff;font-size:24px;line-height:1;cursor:pointer}\
.x:hover{background:rgba(255,255,255,.2)}\
.chat{height:min(310px,calc(100vh - 330px));min-height:120px;padding:12px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:8px;transition:opacity .35s}\
.chat.out{opacity:0}\
.row{display:flex;align-items:flex-end;gap:7px;transform-origin:0 100%;animation:pop .42s cubic-bezier(.3,1.7,.5,1) both}\
.row.me{flex-direction:row-reverse;transform-origin:100% 100%}\
.row img{width:30px;height:30px;border-radius:50%;flex:none;background:#fff}\
.say{max-width:258px;padding:7px 12px 8px;border-radius:16px 16px 16px 5px;background:#fff;color:#1d2733;font-size:14.5px;line-height:1.35;box-shadow:0 1px 3px rgba(10,16,30,.16);text-wrap:balance}\
.me .say{border-radius:16px 16px 5px 16px;background:#dcf8c6}\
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
@keyframes open{from{opacity:0;transform:scale(.7) translateY(20px)}}\
@keyframes pop{from{opacity:0;transform:scale(.5) translateY(14px)}}\
@keyframes dot{0%,60%,100%{transform:none;opacity:.5}30%{transform:translateY(-5px);opacity:1}}\
@keyframes hop{0%,100%{transform:none}25%{transform:translateY(-12px) rotate(-7deg)}50%{transform:translateY(0) scale(1.06,.94)}70%{transform:translateY(-5px) rotate(5deg)}}\
@media (max-width:575px){:host{right:12px;bottom:12px}.go{width:60px;height:60px}.badge{width:25px;height:25px}.panel{bottom:72px}}\
@media (prefers-reduced-motion:reduce){*,.go.hop{animation:none!important;transition:none!important}}\
@media (max-width:359px){.note{white-space:normal}.join{font-size:16px}}\
@media print{:host{display:none}}';

  function el(name, cls, text) {
    var e = document.createElement(name);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  var brand = tag.getAttribute('data-brand');
  function face() {                                // the mascot: a looping clip, or its still picture
    var f;
    if (light || !B.clips.length) { f = el('img', 'face'); f.alt = ''; f.src = IMG + brand + '.jpg' + V; return f; }
    f = el('video', 'face');
    f.muted = true; f.playsInline = true; f.preload = 'auto';
    f.poster = IMG + brand + '.jpg' + V;
    f.setAttribute('aria-hidden', 'true');
    return f;
  }
  var clipQueue = [];
  function play(f) {                               // one random clip, once; it ends on the pose it started with
    if (!f.play) return;
    if (!clipQueue.length) clipQueue = shuffle(B.clips);
    f.src = IMG + clipQueue.pop() + V;
    var p = f.play(); if (p) p.catch(function () {});
  }

  function start() {
    var host = el('div'); host.id = 'wa-community';
    var root = host.attachShadow({ mode: 'open' });
    var css = el('style'); css.textContent = CSS; root.appendChild(css);

    var panel = el('section', 'panel'); panel.hidden = true; panel.id = 'p';
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'WhatsApp community');
    var top = el('div', 'top'), big = face(), title = el('div'), x = el('button', 'x', '×');
    title.appendChild(el('b', '', 'WhatsApp Community'));
    title.appendChild(el('small', '', 'Sample chat'));
    x.type = 'button'; x.setAttribute('aria-label', 'Close');
    top.appendChild(big); top.appendChild(title); top.appendChild(x);
    var chat = el('div', 'chat'); chat.setAttribute('aria-hidden', 'true');
    var foot = el('div', 'foot'), join = el('a', 'join');
    join.href = JOIN; join.target = '_blank'; join.rel = 'noopener';
    join.innerHTML = WA; join.appendChild(el('span', '', 'Join WhatsApp Community'));
    var note = el('p', 'note', 'Members and the organiser can see your number. '), tc = el('a', '', 'T&C');
    tc.href = '/assets/tnc.pdf'; tc.target = '_blank'; note.appendChild(tc);
    foot.appendChild(join); foot.appendChild(note);
    panel.appendChild(top); panel.appendChild(chat); panel.appendChild(foot);

    var go = el('button', 'go'), small = face(), badge = el('span', 'badge');
    go.type = 'button'; go.setAttribute('aria-label', 'WhatsApp community');
    go.setAttribute('aria-expanded', 'false'); go.setAttribute('aria-controls', 'p');
    badge.innerHTML = WA; go.appendChild(small); go.appendChild(badge);
    root.appendChild(panel); root.appendChild(go);
    document.body.appendChild(host);

    /* the conversations: a new random order each time they have all been told */
    var queue = [], timer = 0, isOpen = false;
    function later(fn, ms) { clearTimeout(timer); timer = setTimeout(fn, ms); }
    function bubble(who, text) {
      var row = el('div', 'row' + (who === B.me ? ' me' : '')), pic = el('img'), say = el('div', 'say');
      pic.src = IMG + WHO[who].toLowerCase() + '.png' + V; pic.alt = '';
      if (who !== B.me) say.appendChild(el('i', '', WHO[who]));
      if (text) say.appendChild(document.createTextNode(text));
      else { var d = el('span', 'dots'); d.innerHTML = '<u></u><u></u><u></u>'; say.appendChild(d); }
      row.appendChild(pic); row.appendChild(say); chat.appendChild(row);
      return row;
    }
    function next() {
      if (!queue.length) queue = shuffle(B.chats);
      var lines = queue.pop(), i = 0;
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

    function open(yes) {
      if (yes === isOpen) return;
      isOpen = yes; panel.hidden = !yes; go.setAttribute('aria-expanded', String(yes));
      clearTimeout(timer);
      if (yes) { next(); play(big); x.focus({ preventScroll: true }); }
      else go.focus({ preventScroll: true });
    }
    go.addEventListener('click', function () { open(!isOpen); });
    x.addEventListener('click', function () { open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });
    document.addEventListener('pointerdown', function (e) { if (isOpen && e.composedPath().indexOf(host) < 0) open(false); });
    document.addEventListener('visibilitychange', function () {   // nothing runs in a hidden tab
      if (!isOpen) return;
      if (document.hidden) clearTimeout(timer); else next();
    });
    if (big.play) big.addEventListener('ended', function () { setTimeout(function () { if (isOpen) play(big); }, 1200); });

    /* the closed button: the mascot moves on arrival, on hover, and now and then; three times at most by itself */
    function cheer() {
      if (still || isOpen || document.hidden) return;
      play(small);
      go.classList.remove('hop'); void go.offsetWidth; go.classList.add('hop');
    }
    go.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse' && small.paused) play(small); });
    setTimeout(cheer, 1500); setTimeout(cheer, 15000); setTimeout(cheer, 45000);
  }

  function idle() { (window.requestIdleCallback || setTimeout)(start, { timeout: 2000 }); }
  if (document.readyState === 'complete') idle(); else window.addEventListener('load', idle);
})();
