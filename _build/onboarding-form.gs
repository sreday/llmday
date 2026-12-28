/**
 * Speaker onboarding backend - Google Apps Script web app.
 *
 * Serves the hidden /<event>/onboarding/ pages (template: _event_template/_templates/onboarding.html,
 * facts built by _event_template/_build/generate.py). The page posts:
 *   { action: 'preview' | 'send', pass, brand, emails: [...], event: {...facts...}, website (honeypot), page }
 * The script owns the ONE universal "Info for speakers" email (composeOnboarding below), fills it with the
 * event facts, and on 'send' emails it From the brand alias, To that same alias (hello@ is deliberately NOT
 * copied - Marek's call 2026-09-12), with every speaker in Bcc. 'schedule' (delay_minutes, e.g. 60) instead
 * leaves a Gmail DRAFT and a time-based trigger sends it later (processQueue): Mark can still edit the draft,
 * and deleting the draft cancels the send. New scope for that: run testSchedule() once from the editor to
 * grant the triggers permission before redeploying.
 * The thread is labelled "Speaker onboarding" and ARCHIVED (v11, Marek 2026-09-22: "it goes in Sent with the
 * speaker in Bcc, bumped up to the inbox if they reply"): the self-addressed copy stays out of the Inbox, and a
 * reply from a speaker brings the thread back into the Inbox by itself. 'preview' returns subject + html only.
 *
 * Abuse guards (the /exec URL is public): passphrase checked against the Script Property
 * ONBOARDING_PASSPHRASE; 3 wrong attempts -> locked 15 min, 10 -> locked 24 h (a correct passphrase resets
 * the counter; clear a lock by deleting the ONBOARDING_LOCK property); daily caps of 50 sends / 500
 * recipients; max 50 recipients per send (Apps Script limit); template, sender and links are pinned here,
 * so a leaked passphrase can only send THIS email to more people, never arbitrary content.
 *
 * Deploy (one-time, from the Google account that sends as mark@sreday.com / mark@llmday.com / mark@platformday.com):
 *   1. https://script.google.com -> New project -> paste this file -> save as "Speaker onboarding".
 *   2. Project Settings (gear) -> Script properties -> add ONBOARDING_PASSPHRASE = <the passphrase>.
 *   3. Deploy -> New deployment -> type "Web app" -> Execute as: Me -> Who has access: Anyone.
 *   4. Authorise the Gmail scope when prompted, copy the .../exec URL.
 *   5. Put that URL into home/metadata.yml -> onboarding_form_url in sreday, llmday AND platformday, rebuild.
 *   Re-deploy after editing: Deploy -> Manage deployments -> edit -> new version (the URL stays the same).
 *   v10 (2026-09-22): version bump only, so the /onboarding/ pages can tell a fresh deployment from the stale v9 one.
 *   v11 (2026-09-22): the sent thread is archived (labelled, read) instead of pulled into the Inbox.
 *   v12 (2026-10-11): FAQ gains the promo cards link (<event>/teasers/) and speaker certificates; the visa letter
 *   point is gone (Marek: "it's being misunderstood too often").
 *   v13 (2026-10-30): the slides line links the Deck dump page (<brand site>/deckdump/?event=<slug>) and the FAQ says
 *   the slides go up on the talk page after the conference.
 *   v14 (2026-11-05): the slides bullet links the Deck dump on a bold "here"; the FAQ slides line (a repeat) and the
 *   "If the budget allows ... speaker dinner" line are gone (a dinner text set in metadata still shows).
 *   v15 (2026-11-11, Marek's revised email): a "LIVE Q&A" bullet with the event's Sniff page and the speakers' PIN,
 *   promo cards moved up into "What happens now", the "As speakers confirm" bullet gone, shorter laptop / travel
 *   FAQ lines, certificates line points at certified.fyi. The script asks Snout for the Sniff link
 *   (GET https://scan.sreday.com/api/sniff/link, header X-Sniff-Key = Script Property SNIFF_LINK_KEY, copied from
 *   scan.sreday.com/sniff), so the secret link never sits in a public repo. No key, no Luma event yet, or Snout
 *   down: the email goes without the LIVE Q&A bullet and the preview says why. New scope (external requests):
 *   run testSniffLink() once from the editor before redeploying.
 *   v16 (2026-11-23, Marek: "emphasize the deck dump more"): the Deck dump is its own bullet with a bold name and
 *   says the slides go on the talk page right after the conference; the laptop line stands alone.
 *   v17 (2026-12-03): the timer's run retries itself. On 2026-12-03 the one-off timer fired on time and died on
 *   Google's lock service ("We're sorry, a server error occurred" at lock.waitLock), so the draft waited for good.
 *   processQueue now runs with or without the lock and, if anything still fails, sets a new timer 3 minutes on.
 *   v18 (2026-12-28): brand "conf42" (conf42.com/<event>/onboarding/): Marek's own "Instructions for speakers" email
 *   (composeConf42), from mark@conf42.com. That address is a Gmail "send mail as" of mark@sreday.com; when it is
 *   missing the script refuses, a Conf42 email never leaves from another address. The day sites' email is unchanged.
 */

var BRANDS = {
  sreday:      { inbox: 'hello@sreday.com',      from: 'mark@sreday.com',      site: 'sreday.com',      code: 'SRE20' },
  llmday:      { inbox: 'hello@llmday.com',      from: 'mark@llmday.com',      site: 'llmday.com',      code: 'LLM20' },
  platformday: { inbox: 'hello@platformday.com', from: 'mark@platformday.com', site: 'platformday.com', code: 'PLATFORM20' },
  // PEC: no mark@promptengineering.rocks alias exists, so it sends from the LLMday alias
  pec:         { inbox: 'hello@promptengineering.rocks', from: 'mark@llmday.com', site: 'promptengineering.rocks', code: 'PEC20' },
  conf42:      { inbox: 'mark@conf42.com', from: 'mark@conf42.com', site: 'conf42.com', online: true }
};
var SENDER_NAME = 'Mark Pawlikowski';
var LEAD_LABEL = 'Speaker onboarding';
var MAX_RECIPIENTS = 50;           // Apps Script: recipients per message
var MAX_SNORT = 99;                // Conf42 drafts that Snort sends itself over Gmail's API (Marek 2026-12-28: 100, Mark's own To included)
var DAILY_MAX_SENDS = 50;
var DAILY_MAX_RECIPIENTS = 500;
var LOCK_STEPS = { 3: 15 * 60, 10: 24 * 60 * 60 };   // failed attempts -> lock seconds
var MAX_DELAY_MINUTES = 24 * 60;   // 'schedule' can defer a send by at most a day
var RETRY_MS = 3 * 60 * 1000;      // a timer run that failed tries again this much later
var SNIFF_API = 'https://scan.sreday.com/api/sniff/link';

function doGet() {
  // Health check. Never reveals the passphrase, only whether one is configured and whether the endpoint is locked.
  var lock = readJson('ONBOARDING_LOCK');
  return respond({ ok: true, service: 'speaker-onboarding', passphrase_set: !!expectedPassphrase(),
                   failed_attempts: lock.count || 0, locked_for: currentLock(), queued: (readJson('ONBOARDING_QUEUE').items || []).length, sniff_key_set: !!sniffKey(), version: 18, conf42_sender: GmailApp.getAliases().indexOf(BRANDS.conf42.from) !== -1 });   // v18: Conf42
}

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e.postData.contents);
  } catch (err) {
    return respond({ ok: false, error: 'bad json' });
  }
  if (data.website) return respond({ ok: true });            // honeypot -> pretend success

  var lock = currentLock();
  if (lock > 0) return respond({ ok: false, error: 'locked', retry_in: lock });
  if (!authorized(data.pass)) {
    var retry = registerFailure();
    return retry > 0 ? respond({ ok: false, error: 'locked', retry_in: retry }) : respond({ ok: false, error: 'unauthorized' });
  }
  resetFailures();                                             // a correct passphrase clears the ladder

  var brand = BRANDS[String(data.brand || '').toLowerCase()];
  if (!brand) return respond({ ok: false, error: 'bad brand' });
  var ev = brand.online ? normalizeConf42(data.event || {}) : normalizeEvent(data.event || {}, brand);
  if (!ev) return respond({ ok: false, error: 'bad event' });
  var sniff = brand.online ? { ok: false, error: 'online event' } : sniffLink(String(data.brand || '').toLowerCase(), (data.event || {}).slug);
  ev.sniff = sniff.ok ? sniff : null;
  var emails = normalizeEmails(data.emails);
  if (emails.bad.length) return respond({ ok: false, error: 'invalid emails', bad: emails.bad });
  var bySnort = !!brand.online && data.action === 'schedule' && data.by === 'snort';   // Snort is the only sender: no timer here
  if (emails.ok.length > (bySnort ? MAX_SNORT : MAX_RECIPIENTS)) return respond({ ok: false, error: 'too many' });

  var mail = brand.online ? composeConf42(ev) : composeOnboarding(ev, brand);
  if (brand.online && GmailApp.getAliases().indexOf(brand.from) === -1) return respond({ ok: false, error: 'no sender' });
  var from = GmailApp.getAliases().indexOf(brand.from) !== -1 ? brand.from : Session.getEffectiveUser().getEmail();

  if (data.action === 'preview') {
    return respond({ ok: true, subject: mail.subject, html: mail.html, text: mail.text, from: from, to: from, recipients: emails.ok.length,
                     sniff: sniff.ok ? 'included' : 'left out: ' + sniff.error });
  }
  if (!emails.ok.length) return respond({ ok: false, error: 'no recipients' });
  var delay = parseInt(data.delay_minutes, 10);
  delay = delay > 0 ? Math.min(delay, MAX_DELAY_MINUTES) : 0;
  if (data.action === 'schedule' && !delay) return respond({ ok: false, error: 'bad delay' });
  if (!dailyBudget(emails.ok.length)) return respond({ ok: false, error: 'too many today' });

  var options = { name: SENDER_NAME, bcc: emails.ok.join(','), htmlBody: mail.html };
  if (from === brand.from) options.from = brand.from;
  // To = the sending alias itself (Gmail needs one To address); speakers only ever see Bcc.
  var draft = GmailApp.createDraft(from, mail.subject, mail.text, options);

  if (data.action === 'schedule') {
    var due = Date.now() + delay * 60000;
    if (bySnort) {
      Logger.log('Onboarding drafted for Snort: %s -> %s recipients', ev.event_name, emails.ok.length);
      return respond({ ok: true, scheduled: emails.ok.length, at: new Date(due).toISOString(), delay_minutes: delay });
    }
    try {
      scheduleTrigger(delay * 60000 + 15000);
    } catch (err) {                                   // triggers scope not granted yet (run testSchedule once)
      try { draft.deleteDraft(); } catch (e2) {}
      Logger.log('Cannot schedule, trigger permission missing: ' + err);
      return respond({ ok: false, error: 'no trigger permission' });
    }
    enqueue({ id: draft.getId(), due: due, subject: mail.subject, recipients: emails.ok.length });
    Logger.log('Onboarding scheduled: %s -> %s recipients at %s (draft %s)', ev.event_name, emails.ok.length, new Date(due).toISOString(), draft.getId());
    return respond({ ok: true, scheduled: emails.ok.length, at: new Date(due).toISOString(), delay_minutes: delay });
  }

  var message = draft.send();
  fileThread(message);
  snapLog('onboarding', 'sent', { source: 'onboarding-form', brand: String(data.brand || '').toLowerCase(), event: ev.event_name,
                                  recipients: emails.ok.length, subject: mail.subject, thread: threadOf(message) });
  Logger.log('Onboarding sent: %s -> %s recipients (bcc) from %s [%s]', ev.event_name, emails.ok.length, from, emails.ok.join(', '));
  return respond({ ok: true, sent: emails.ok.length });
}

// Label the sent message's thread and keep it OUT of the Inbox (it lives in Sent). A mail sent To this very
// account lands in the Inbox as a received copy, so archive it; Gmail un-archives the thread when a speaker replies.
function fileThread(message) {
  try {
    var thread = message.getThread();
    thread.moveToArchive();
    thread.markRead();
    var label = GmailApp.getUserLabelByName(LEAD_LABEL) || GmailApp.createLabel(LEAD_LABEL);
    thread.addLabel(label);
  } catch (err) {
    Logger.log('Sent, but could not file the thread: ' + err);
  }
}

// ---- scheduled sends ----------------------------------------------------------
// Queue of {id: draftId, due: epoch ms, subject, recipients} in the ONBOARDING_QUEUE property; a one-off
// time-based trigger runs processQueue(), which sends every due draft still present (a deleted draft = cancelled).

function enqueue(item) {
  var q = readJson('ONBOARDING_QUEUE');
  q.items = (q.items || []).concat([item]);
  props().setProperty('ONBOARDING_QUEUE', JSON.stringify(q));
}

function scheduleTrigger(ms) {
  ScriptApp.newTrigger('processQueue').timeBased().after(Math.max(ms, 60000)).create();
}

function clearQueueTriggers() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() !== 'processQueue') return;
    try { ScriptApp.deleteTrigger(t); } catch (err) { Logger.log('Could not delete trigger (Apps Script flake, harmless): ' + err); }
  });
}

function processQueue() {
  // The lock only keeps two timers from sending at once; a draft can be sent only once anyway (the second
  // send finds it gone), so a lock service that is down must not stop the send.
  var lock = null;
  try { lock = LockService.getScriptLock(); lock.waitLock(20000); } catch (err) { Logger.log('No lock, going on without it: ' + err); lock = null; }
  try {
    var items = readJson('ONBOARDING_QUEUE').items || [], now = Date.now(), keep = [];
    items.forEach(function (it) {
      if (it.due > now + 30000) { keep.push(it); return; }       // not due yet (triggers fire with ~1 min granularity)
      var draft = null, gone = false;
      try { draft = GmailApp.getDraft(it.id); } catch (err) { gone = /not found|invalid/i.test(String(err)); draft = null; }
      if (!draft) {
        if (gone || (it.tries || 0) >= 5) { Logger.log('Scheduled draft gone, treating as cancelled: ' + it.subject); return; }
        it.tries = (it.tries || 0) + 1; it.due = now + RETRY_MS; keep.push(it);   // Gmail did not answer: try again
        return;
      }
      try {
        var sentMsg = draft.send();
        fileThread(sentMsg);
        snapLog('onboarding', 'sent', { source: 'onboarding-form', recipients: it.recipients, subject: it.subject, thread: threadOf(sentMsg),
                                        note: 'scheduled send' });
        Logger.log('Scheduled onboarding sent: %s (%s recipients)', it.subject, it.recipients);
      } catch (err) {
        Logger.log('Scheduled send FAILED for %s: %s', it.subject, err);
        snapLog('onboarding', 'failed', { source: 'onboarding-form', recipients: it.recipients, subject: it.subject, reason: err,
                                          note: 'scheduled send, try ' + ((it.tries || 0) + 1) + ' of 6' });
        if ((it.tries || 0) < 5) { it.tries = (it.tries || 0) + 1; it.due = now + RETRY_MS; keep.push(it); }
      }
    });
    props().setProperty('ONBOARDING_QUEUE', JSON.stringify({ items: keep }));
    clearQueueTriggers();
    if (keep.length) {
      var next = Math.min.apply(null, keep.map(function (i) { return i.due; }));
      scheduleTrigger(next - Date.now() + 15000);
    }
  } catch (err) {
    Logger.log('processQueue failed, trying again in 3 minutes: ' + err);
    try { scheduleTrigger(RETRY_MS); } catch (e2) { Logger.log('Could not set the retry timer: ' + e2); }
  } finally {
    if (lock) { try { lock.releaseLock(); } catch (e3) {} }
  }
}

// Run ONCE from the editor after pasting v5: creates + removes a trigger so Google asks for the new
// "manage triggers" permission. Without this, 'schedule' calls from the website fail.
function testSchedule() {
  var t = ScriptApp.newTrigger('processQueue').timeBased().after(60 * 60 * 1000).create();
  // deleteTrigger right after create() sometimes throws "Unexpected error ... deleteTrigger" - harmless:
  // the leftover trigger just runs processQueue once in an hour and cleans itself up.
  try { ScriptApp.deleteTrigger(t); } catch (err) { Logger.log('Trigger created (permission OK) but immediate delete failed: ' + err); }
  Logger.log('Trigger permission OK. Queue: ' + JSON.stringify(readJson('ONBOARDING_QUEUE')));
}

// ---- the email --------------------------------------------------------------
// Written ONCE in a tiny markup: *bold*, [label](url), "- " bullets (a "\n" inside a bullet = continuation
// line), "1. " numbered items, "" = blank line, "[y] "/"[g] " prefix = yellow/green highlighted line (HTML only).
// renderText()/renderHtml() turn the same lines into the plain-text and HTML bodies. Wording: Marek, 2026-09-12.

function composeOnboarding(ev, brand) {
  var talk = Math.max(ev.slot_minutes - 5, 5);
  var lines = [
    'Hello!',
    '',
    "We're excited to have you speaking at [" + ev.event_name + '](' + ev.event_url + ') on ' + ev.date + '.',
    '',
    'Venue: *' + ev.venue_name + '*' + (ev.venue_address && ev.venue_address !== ev.venue_name ? ', ' + ev.venue_address : ''),
    '',
    "[y] This conference is strictly in-person and *there's no option to present remotely*",
    ''
  ];
  if (ev.extra) { lines.push(ev.extra); lines.push(''); }
  lines = lines.concat([
    'What happens now:',
    '',
    '- Your participation is confirmed and your talk is added to the website',
    ev.is_free
      ? '- Please register for your free ticket here: [' + ev.tickets_url + '](' + ev.tickets_url + ')'
      : '- Please redeem your free ticket with the code *SPEAKERFREE* here: [' + ev.tickets_url + '](' + ev.tickets_url + ')' + String.fromCharCode(10) + '  (on luma, select the general self funding / general admission, and then find "Add a coupon" in the top right corner)',
    '- Speaking slots are ' + ev.slot_minutes + ' minutes (' + talk + ' min talk + 5 min Q&A)'
  ]);
  if (ev.sniff) {   // v15: the event's Sniff page (live Q&A), when Snout has one
    lines.push('- LIVE Q&A - you can use our app: [' + ev.sniff.url + '](' + ev.sniff.url + ').' + String.fromCharCode(10) + '  ' +
               'PIN to access your dashboard and the mobile app: *' + ev.sniff.pin + '*');
  }
  lines = lines.concat([
    '- You will present from your own laptop',
    "- *Deck dump*: please upload the final version of your slides [*here*](" + ev.deckdump_url + ") before the event. We'll post them on your talk page right after the conference.",
    '- The v1 schedule will be published as soon as we get most speakers confirmed',
    '- Most regular talks will take place in the afternoon, between 12PM-6PM. Some last minute schedule changes may happen, so please avoid tight travel planning.',
    '- Promo cards: [' + ev.event_url + 'teasers/](' + ev.event_url + 'teasers/). You can post about your session straight away!',
    '- We may use AI to create graphics and short videos about your talk for social media promotion. Please let us know if you would prefer to opt out.',
    '',
    '[g] Please reply with a quick "OK" so we know everything is accepted and acknowledged.',
    ''
  ]);
  if (ev.dinner.toLowerCase() !== 'none' && ev.dinner.toUpperCase() !== 'TBC') {   // v14: no "maybe a dinner" line; only a set dinner text is shown
    lines.push(ev.dinner);
    lines.push('');
  }
  lines = lines.concat([
    'See you soon,',
    'Mark',
    '',
    '*FAQ:*',
    '',
    '1. Expected attendance - around ' + (ev.attendees || 100) + ' people',
    '1. There will be WiFi access in the venue',
    '1. Previous ' + ev.brand_name + ' talks: ' + (ev.youtube_url ? '[' + ev.youtube_url + '](' + ev.youtube_url + ')' : 'on our YouTube channel'),
  ].concat(ev.is_free ? [
    '1. The event is free to attend - feel free to invite your team and friends: [' + ev.tickets_url + '](' + ev.tickets_url + ')'
  ] : [
    '1. Bring a friend for free with the code *PLUSONE*',
    '1. 50% off for your team and colleagues - share code *DREAMTEAM*',
    '1. 20% off code you can spread everywhere on social media: *' + brand.code + '*'
  ]).concat([
    '1. Laptop connection to present: either wireless (google meet / zoom), or wired (hdmi / usb-c).',
    '1. Travel / accommodation / speaker compensation - unfortunately, not covered',
    "1. Your company wants to sponsor the event? Here's the form: [" + ev.event_url + '#sponsors](' + ev.event_url + '#sponsors)',
    "1. We'll distribute speaker certificates for every successfully delivered session after the conference. Look up ~certified.fyi~ in your spam folder."
  ]));
  return {
    subject: ev.event_name + ' - ' + ev.month_day + ' - Info for speakers',
    text: renderText(lines),
    html: renderHtml(lines)
  };
}

// Conf42's email, as Marek sent it for Chaos Engineering 2026: only the event, its links and the dates change.
var CONF42 = {
  linkedin: 'https://www.linkedin.com/in/marek-pawlikowski/',
  upload:   'https://drive.google.com/drive/folders/1vM_-_JZ8lgWUUyTmWxgOPxExw-FESPRG',
  discord:  'https://discord.gg/mvHyZzRGaQ'
};

// null when a fact is missing: this email has no sensible fallback for a date.
function normalizeConf42(raw) {
  var ev = { slug: String(raw.slug || ''), event_name: clean(raw.event_name, 80), kick_off: clean(raw.kick_off, 40),
             soft_deadline: clean(raw.soft_deadline, 40), hard_deadline: clean(raw.hard_deadline, 40) };
  var day = /^[A-Z][a-z]+day, [A-Z][a-z]+ [0-9]{1,2}$/;
  return /^[a-z0-9-]{3,60}$/.test(ev.slug) && /^Conf42 /.test(ev.event_name) && day.test(ev.kick_off) &&
         day.test(ev.soft_deadline) && day.test(ev.hard_deadline) ? ev : null;
}

function composeConf42(ev) {
  var page = 'conf42.com/' + ev.slug, green = 'background-color:#d9ead3';
  function a(url, label, style) { return '<a href="' + url + '"' + (style ? ' style="' + style + '"' : '') + '>' + label + '</a>'; }
  var items = [
    { t: 'Conference full lineup: ' + page,
      h: '<b>Conference full lineup: </b>' + a('https://' + page, page, green) },
    { t: 'Record using conf42.com/record (works best on Chrome and Edge, Safari not supported).\n\nWhen you press Stop, please click "Upload to Conf42 drive automatically" and wait for "All done" - your video (and slides, if any) are with us, nothing else to do.',
      h: 'Record using ' + a('https://conf42.com/record', 'conf42.com/record') + ' (works best on Chrome and Edge, Safari not supported).<br><br>When you press Stop, please click "Upload to Conf42 drive automatically" and wait for "All done" - your video (and slides, if any) are with us, nothing else to do.' },
    { t: "If the tool doesn't work for you, feel free to use zoom, google meet, streamyard with your powerpoint and your face camera - we'll add overlays in post.\nUpload your talk video (.mp4) and slides (.pdf) to the Manual upload folder: " + CONF42.upload,
      h: "If the tool doesn't work for you, feel free to use zoom, google meet, streamyard with your powerpoint and your face camera - we'll add overlays in post.<br>Upload your talk video (.mp4) and slides (.pdf) to the " + a(CONF42.upload, '<b>Manual upload folder</b>') + '.' },
    { t: 'Share promo assets on LinkedIn: ' + page + '/teasers\nA personal post like "hey, I\'m speaking at Conf42, join me!"',
      h: '<b>Share promo assets on LinkedIn</b>: ' + a('https://' + page + '/teasers', page + '/teasers') + '<br>A personal post like "hey, I\'m speaking at Conf42, join me!"' },
    { t: "Ping me when you're done: reply here in this thread. That's it, we edit and publish it." },
    { t: "Join us on Discord (" + CONF42.discord + ") and drop a message - we're trying to get some movement inside the server",
      h: 'Join us on ' + a(CONF42.discord, '<b>Discord</b>') + " and drop a message - we're trying to get some movement inside the server" },
    { t: "Missing a co-speaker? Let me know, we'll add them." },
    { t: 'Any problems with the tool? Tell me in this thread!' },
    { t: 'Soft upload deadline - ' + ev.soft_deadline + ' - EOD in your timezone\nHard upload deadline - ' + ev.hard_deadline + ' - EOD in your timezone',
      h: '<span style="' + green + '">Soft upload deadline - ' + ev.soft_deadline + ' - EOD in your timezone<br>Hard upload deadline - ' + ev.hard_deadline + ' - EOD in your timezone</span>' }
  ];
  var head = ["We're excited to have you speaking at " + ev.event_name + '!', 'Kick off - ' + ev.kick_off + ' - start 5PM GMT'];
  var bye = ['Good luck & take care,', 'Kind regards,', 'Mark'];
  return {
    subject: 'Your talk @ ' + ev.event_name + ' - Instructions for speakers',
    text: head.concat(["Hi I'm Mark, let's connect on Linkedin! " + CONF42.linkedin, '']).join('\n') + '\n' +
          items.map(function (i, n) { return (n + 1) + '. ' + i.t; }).join('\n\n') + '\n\n' + bye.join('\n'),
    html: '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#222">' +
          '<p style="font-size:18px;font-weight:bold;line-height:1.5;color:#0b5394">' + head.map(esc).join('<br>') +
          '<br><span style="color:#000">Hi I\'m Mark, let\'s ' +
          a(CONF42.linkedin, 'connect on <span style="background-color:#0b5394;color:#fff">&nbsp;Linkedin&nbsp;</span>', 'color:#000') + ' !</span></p>' +
          '<ol>' + items.map(function (i) { return '<li style="margin:0 0 18px 15px">' + (i.h || esc(i.t)) + '</li>'; }).join('') + '</ol>' +
          '<p>' + bye.map(esc).join('<br>') + '</p></div>'
  };
}

var INLINE_LINK = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;
var INLINE_BOLD = /\*([^*\n]+)\*/g;
var INLINE_ITALIC = /~([^~\n]+)~/g;   // v15: ~certified.fyi~ (tildes never occur in the links)
var HIGHLIGHT = { y: '#fff59d', g: '#c8e6c9' };

function renderText(lines) {
  var n = 0;
  return lines.map(function (l) {
    var m = /^\d+\. (.*)$/.exec(l);
    if (m) { n += 1; l = n + '. ' + m[1]; } else if (!/^- /.test(l)) { n = 0; }
    return l.replace(/^\[[yg]\] /, '')
            .replace(INLINE_LINK, function (_, label, url) { return label === url ? url : label + ' (' + url + ')'; })
            .replace(INLINE_BOLD, '$1')
            .replace(INLINE_ITALIC, '$1');
  }).join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

function renderHtml(lines) {
  var out = [], list = null;   // list = 'ul' | 'ol' | null
  function closeList() { if (list) { out.push('</' + list + '>'); list = null; } }
  function inline(s) {
    return esc(s).replace(INLINE_LINK, function (_, label, url) { return '<a href="' + url + '">' + label + '</a>'; })
                 .replace(INLINE_BOLD, '<b>$1</b>')
                 .replace(INLINE_ITALIC, '<i>$1</i>')
                 // v15: a second line in a bullet is grey only when it is a "(...)" note; the Sniff PIN line stays plain
                 .replace(/\n\s*(\(?)/g, function (_, p) { return p ? '<br><span style="color:#555">(' : '<br><span>'; }) + (/\n/.test(s) ? '</span>' : '');
  }
  var para = [];
  function flushPara() { if (para.length) { out.push('<p>' + para.join('<br>') + '</p>'); para = []; } }
  lines.forEach(function (l) {
    var m;
    if ((m = /^- ([\s\S]*)$/.exec(l))) { flushPara(); if (list !== 'ul') { closeList(); out.push('<ul>'); list = 'ul'; } out.push('<li>' + inline(m[1]) + '</li>'); }
    else if ((m = /^\d+\. (.*)$/.exec(l))) { flushPara(); if (list !== 'ol') { closeList(); out.push('<ol>'); list = 'ol'; } out.push('<li>' + inline(m[1]) + '</li>'); }
    else if ((m = /^\[([yg])\] (.*)$/.exec(l))) { flushPara(); closeList(); out.push('<p><span style="background:' + HIGHLIGHT[m[1]] + '">' + inline(m[2]) + '</span></p>'); }
    else if (l === '') { flushPara(); closeList(); }
    else { closeList(); para.push(inline(l)); }
  });
  flushPara(); closeList();
  return '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:#111">' + out.join('\n') + '</div>';
}

// ---- Sniff (live Q&A) --------------------------------------------------------

function sniffKey() { return String(props().getProperty('SNIFF_LINK_KEY') || '').trim(); }

// The event's Sniff page and PIN from Snout, by brand + the site's event folder ("2026-london-q4").
// { ok: true, url, pin } or { ok: false, error }. Never throws: the email simply goes without the bullet.
function sniffLink(brandKey, slug) {
  slug = String(slug || '');
  if (!/^[0-9]{4}-[a-z0-9-]+-q[1-4]$/.test(slug)) return { ok: false, error: 'no event folder' };
  var key = sniffKey();
  if (!key) return { ok: false, error: 'Script Property SNIFF_LINK_KEY is not set' };
  try {
    var resp = UrlFetchApp.fetch(SNIFF_API + '?brand=' + encodeURIComponent(brandKey) + '&event=' + encodeURIComponent(slug),
                                 { headers: { 'X-Sniff-Key': key }, muteHttpExceptions: true, followRedirects: false });
    var body = JSON.parse(resp.getContentText() || '{}');
    if (resp.getResponseCode() === 200 && body.ok && /^https:[/][/]scan[.]sreday[.]com[/]sniff[/][a-z0-9-]+$/.test(String(body.url)) && /^[0-9]{4}$/.test(String(body.pin))) {
      return { ok: true, url: String(body.url), pin: String(body.pin) };
    }
    return { ok: false, error: body.error || ('Snout answered ' + resp.getResponseCode()) };
  } catch (err) {
    return { ok: false, error: 'Snout unreachable: ' + err };
  }
}

// Run once from the editor after pasting v15: grants the external-request scope and checks the key.
function testSniffLink() {
  Logger.log(JSON.stringify(sniffLink('sreday', '2026-campinas-q4')));
}

// ---- validation -------------------------------------------------------------

function normalizeEvent(raw, brand) {
  var slug = /^[a-z0-9-]{3,60}$/.test(String(raw.slug || '')) ? String(raw.slug) : '';
  var site = 'https://' + brand.site + '/';
  var okUrl = function (u, fallback) {
    u = clean(u, 300);
    return (/^https:\/\/(www\.)?/.test(u) && u.replace(/^https:\/\/(www\.)?/, '').indexOf(brand.site + '/') === 0) ? u : fallback;
  };
  var ev = {
    brand_name:    clean(raw.brand_name, 40) || brand.site.replace(/\.[a-z]+$/, ''),
    event_name:    clean(raw.event_name, 80),
    city:          clean(raw.city, 60) || 'town',
    date:          clean(raw.date, 60) || 'the conference day',
    month_day:     clean(raw.month_day, 40),
    event_url:     okUrl(raw.event_url, site + (slug ? slug + '/' : '')),
    tickets_url:   okUrl(raw.tickets_url, site + (slug ? slug + '/#tickets' : '')),
    deckdump_url:  site + 'deckdump/' + (slug ? '?event=' + slug : ''),
    venue_name:    clean(raw.venue_name, 120) || 'the venue',
    venue_address: clean(raw.venue_address, 200),
    attendees:     parseInt(raw.attendees, 10) > 0 ? parseInt(raw.attendees, 10) : 0,
    is_free:       raw.is_free === true,                     // luma_is_free from the site build: free events get no ticket codes
    youtube_url:   /^https:\/\/(www\.)?youtube\.com\//.test(String(raw.youtube_url || '')) ? clean(raw.youtube_url, 200) : '',
    calendly_url:  /^https:\/\/calendly\.com\//.test(String(raw.calendly_url || '')) ? clean(raw.calendly_url, 200) : 'https://calendly.com/sreday/30min',
    slot_minutes:  parseInt(raw.slot_minutes, 10) >= 10 && parseInt(raw.slot_minutes, 10) <= 90 ? parseInt(raw.slot_minutes, 10) : 30,
    dinner:        clean(raw.dinner, 300) || 'TBC',
    extra:         clean(raw.extra, 600)
  };
  if (!ev.event_name) ev.event_name = ev.brand_name + ' ' + ev.city;
  if (!ev.month_day) ev.month_day = ev.date.replace(/,\s*\d{4}\s*$/, '');
  return ev;
}

function normalizeEmails(values) {
  var ok = [], bad = [], seen = {};
  (Array.isArray(values) ? values : []).slice(0, 200).forEach(function (v) {
    var e = clean(v, 254).toLowerCase();
    if (!e || seen[e]) return;
    seen[e] = true;
    (/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(e) ? ok : bad).push(e);
  });
  return { ok: ok, bad: bad };
}

// ---- passphrase, lockout, daily budget -------------------------------------

function props() { return PropertiesService.getScriptProperties(); }

function expectedPassphrase() {
  return String(props().getProperty('ONBOARDING_PASSPHRASE') || '').trim();
}

function authorized(pass) {
  var expected = expectedPassphrase();
  return !!expected && String(pass || '').trim() === expected;
}

// seconds remaining on an active lock, else 0
function currentLock() {
  var lock = readJson('ONBOARDING_LOCK');
  var left = Math.ceil(((lock.locked_until || 0) - Date.now()) / 1000);
  return left > 0 ? left : 0;
}

// Count a wrong passphrase; returns lock seconds when this attempt trips a threshold, else 0.
function registerFailure() {
  var lock = readJson('ONBOARDING_LOCK');
  lock.count = (lock.count || 0) + 1;
  var secs = LOCK_STEPS[lock.count] || 0;
  if (secs) lock.locked_until = Date.now() + secs * 1000;
  if (lock.count >= 10) lock.count = 0;          // after the 24 h lock the ladder starts again
  props().setProperty('ONBOARDING_LOCK', JSON.stringify(lock));
  return secs;
}

function resetFailures() {
  props().deleteProperty('ONBOARDING_LOCK');
}

// true when today's budget allows another send of n recipients (and records it)
function dailyBudget(n) {
  var today = Utilities.formatDate(new Date(), 'UTC', 'yyyy-MM-dd');
  var d = readJson('ONBOARDING_DAILY');
  if (d.day !== today) d = { day: today, sends: 0, recipients: 0 };
  if (d.sends + 1 > DAILY_MAX_SENDS || d.recipients + n > DAILY_MAX_RECIPIENTS) return false;
  d.sends += 1; d.recipients += n;
  props().setProperty('ONBOARDING_DAILY', JSON.stringify(d));
  return true;
}

function readJson(key) {
  try { return JSON.parse(props().getProperty(key) || '{}') || {}; } catch (e) { return {}; }
}

// ---- helpers (same as lead-form.gs) -----------------------------------------

function respond(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function clean(v, max) {
  return String(v == null ? '' : v).replace(/[\x00-\x1f\x7f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
}
function esc(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// ---- editor test ------------------------------------------------------------
// Run from the editor: previews (does not send). Flip action to 'send' to send a real one to the inbox only.
function testOnboarding() {
  var e = { postData: { contents: JSON.stringify({
    action: 'preview',
    pass: props().getProperty('ONBOARDING_PASSPHRASE'),
    brand: 'sreday',
    emails: ['hello@sreday.com'],
    event: {
      brand: 'sreday', brand_name: 'SREday', slug: '2026-san-francisco-q4',
      event_name: 'SREday San Francisco 2026 Q4', city: 'San Francisco', date: 'October 2, 2026', month_day: 'October 2',
      event_url: 'https://www.sreday.com/2026-san-francisco-q4/', tickets_url: 'https://www.sreday.com/2026-san-francisco-q4/#tickets',
      venue_name: 'Harness Office', venue_address: '55 Stockton St, San Francisco, CA 94108', attendees: 100,
      youtube_url: 'https://www.youtube.com/@sreday', calendly_url: 'https://calendly.com/sreday/30min',
      slot_minutes: 30, dinner: 'TBC', extra: ''
    }
  }) } };
  Logger.log(doPost(e).getContent());
}

// Conf42: run from the editor. Previews only.
function testConf42() {
  Logger.log(doPost({ postData: { contents: JSON.stringify({ action: 'preview', pass: props().getProperty('ONBOARDING_PASSPHRASE'), brand: 'conf42', emails: [],
    event: { slug: 'devops2027', event_name: 'Conf42 DevOps 2027', kick_off: 'Thursday, January 21', soft_deadline: 'Friday, January 15', hard_deadline: 'Sunday, January 17' } }) } }).getContent());
}

// ---- Snap's mail log (Marek 2026-12-05) -----------------------------------------------------------
// "tie all automated emails to the Snap tool, so it appears in its logs and is debuggable": every send (and every
// failed one) is reported to scan.sreday.com/snap (Log menu, "Automated mail"). Script Property SNAP_MAIL_KEY =
// Snap's DATA_DIR/snap/mailkey (never in this file: the repo is public); without it nothing is reported. The report
// never stops or slows a send by more than a moment, and never throws. Same helper in every form script.
function snapLog(flow, outcome, f) {
  try {
    var key = PropertiesService.getScriptProperties().getProperty('SNAP_MAIL_KEY');
    if (!key) return;
    f = f || {};
    var body = { flow: flow, outcome: outcome, source: f.source || 'apps-script', brand: f.brand || '', event: f.event || '',
                 recipients: f.recipients || 0, subject: f.subject || '', reason: f.reason ? String(f.reason) : '',
                 note: f.note || '', thread: f.thread || '', every: f.every || 0 };
    UrlFetchApp.fetch('https://scan.sreday.com/snap/api/mail', { method: 'post', contentType: 'application/json',
      headers: { Authorization: 'Bearer ' + key }, payload: JSON.stringify(body), muteHttpExceptions: true });
  } catch (err) {
    Logger.log('Snap mail log: report not taken: ' + err);
  }
}
function threadOf(message) {
  try { return message.getThread().getId(); } catch (err) { return ''; }
}
// Editor test: run once after pasting SNAP_MAIL_KEY (it also grants "connect to an external service"). Sends no
// email; Snap's Log menu then lists this flow as "last heard from" just now.
function testSnapLog() {
  snapLog('onboarding', 'checked', { source: 'onboarding-form' });
}
