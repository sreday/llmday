/**
 * Community Hero backend - Google Apps Script web app ("Community hero").
 *
 * Serves the hidden /<event>/communityhero/ pages (template: _event_template/_templates/communityhero.html,
 * facts built by _event_template/_build/generate.py). A person who applied for a Community Hero ticket (a
 * free seat in exchange for telling friends about the event) reports what they did: which actions, links to
 * their posts, screenshots of chats. The script emails ONE message From the brand alias, To anna@<brand>
 * (PEC: anna@llmday.com), Reply-To the hero. The hero gets a short fixed thank-you of their own (v7, 2026-12-24: anybody
 * can type any address there, so nothing from the form goes to it: no text, no links, no pictures). Subject "<Name> - Community Hero - <Event>";
 * body = "<Name> says they have done this for <Event>:" + the action list with details + proof links +
 * the hero's details; screenshots attached raw, renamed "<Name> - proof N.<ext>". The thread is filed in
 * the Inbox unread + important under "Community hero". Anna replies to the thread by hand to confirm the
 * ticket - nothing is automated on that side on purpose.
 *
 * Abuse guards (no passphrase - heroes use this): honeypot, daily cap (COMMUNITYHERO_DAILY property), size
 * and length caps, at most 10 screenshots of 10 MB each and 20 MB in total (Gmail takes 25 MB per message),
 * LinkedIn host check, event URL pinned to the brand domain.
 *
 * Deploy (one-time, from the Google account that sends as mark@sreday.com / mark@llmday.com / mark@platformday.com):
 *   1. https://script.google.com -> New project -> paste this file -> save as "Community hero".
 *   2. Run testCommunityHero once from the editor (authorises Gmail), check the log.
 *   3. Deploy -> New deployment -> type "Web app" -> Execute as: Me -> Who has access: Anyone. Copy the .../exec URL.
 *   4. Put that URL into home/metadata.yml -> communityhero_form_url in all four repos, rebuild.
 *   5. Project settings -> Script properties -> COMMUNITYHERO_TOKEN = a long random string; GitHub -> each repo ->
 *      Settings -> Secrets -> Actions -> COMMUNITYHERO_FEED = "<exec URL>?list=1&token=<COMMUNITYHERO_TOKEN>".
 *   Re-deploy after editing: Deploy -> Manage deployments -> edit -> new version (the URL stays the same).
 *
 * v6 (2026-09-28): the list also carries email_sha (SHA-256 of the lowercased email) so the status build can match
 * each hero to the event's Luma guest list and show "approved / pending / declined on Luma".
 *
 * v2 (2026-09-22): every report is also appended to a Google Sheet ("Community heroes", created on first use,
 * id in COMMUNITYHERO_SHEET_ID) that feeds the /status/ Heroes tab: ?list=1&token=<COMMUNITYHERO_TOKEN> returns
 * the rows as JSON without the email column. Rows are never deleted by code. Type "yes" into the "approved"
 * column once the ticket is confirmed and the status page shows a tick.
 */

var BRANDS = {
  sreday:      { from: 'mark@sreday.com',      site: 'sreday.com',      color: '#713660' },
  llmday:      { from: 'mark@llmday.com',      site: 'llmday.com',      color: '#26986A' },
  platformday: { from: 'mark@platformday.com', site: 'platformday.com', color: '#E2971D' },
  // PEC: no PEC mail aliases exist, so it sends from the LLMday alias and Anna's LLMday address gets it
  pec:         { from: 'mark@llmday.com', site: 'promptengineering.rocks', color: '#6b40d8', mail_domain: 'llmday.com' }
};
var SENDER_NAME = 'Mark Pawlikowski';
var TO_USER = 'anna';                       // anna@<brand mail domain> reads the reports
var LEAD_LABEL = 'Community hero';
var DAILY_MAX = 40;                         // reports per day
var MAX_IMAGE_BYTES = 10 * 1024 * 1024;     // per screenshot, same cap as the page
var MAX_SHOTS = 10;
var MAX_TOTAL_BYTES = 20 * 1024 * 1024;    // all screenshots together; Gmail refuses messages over 25 MB
var LIMITS = { name: 80, email: 254, company: 120, role: 120, linkedin: 300, why: 200, other: 300, proof: 2000, detail: 300 };
var ACTIONS = [                             // key on the page -> sentence in the email; proof links are sorted under these by host
  { key: 'linkedin',  text: 'posted on LinkedIn',                                                hosts: ['linkedin.com', 'lnkd.in'] },
  { key: 'social',    text: 'posted on X, Bluesky, Mastodon, Threads, etc.',                    hosts: ['x.com', 'twitter.com', 'bsky.app', 'threads.net', 'threads.com', 'mastodon', 'mstdn', 'fosstodon', 'hachyderm', 'infosec.exchange'] },
  { key: 'community', text: 'shared it in a community (Slack, Discord, WhatsApp, Meetup, etc.)', hosts: ['slack.com', 'discord.com', 'discord.gg', 'whatsapp.com', 'meetup.com', 't.me', 'telegram', 'reddit.com', 'facebook.com', 'lu.ma', 'luma.com'] },
  { key: 'invites',   text: 'messaged friends or colleagues',                                    hosts: [] }
];

// Sorts the proof links under the actions by host name; anything unrecognised ends up under "other".
function classifyLinks(links) {
  var out = { linkedin: [], social: [], community: [], invites: [], other: [] };
  links.forEach(function (l) {
    var host = '';
    try { host = String(l).replace(/^https?:\/\//i, '').split(/[\/?#]/)[0].toLowerCase().replace(/^www\./, ''); } catch (err) { host = ''; }
    var hit = null;
    ACTIONS.forEach(function (a) { if (!hit && a.hosts.some(function (h) { return host === h || host.indexOf(h) !== -1; })) hit = a.key; });
    out[hit || 'other'].push(l);
  });
  return out;
}

function doGet(e) {
  var p = (e && e.parameter) || {};
  if (p.list) {                                    // the status build: ?list=1&token=<COMMUNITYHERO_TOKEN> -> rows as JSON
    var token = props().getProperty('COMMUNITYHERO_TOKEN') || '';
    if (!token || String(p.token || '') !== token) return respond({ ok: false, error: 'forbidden' });
    return respond({ ok: true, rows: listHeroes() });
  }
  return respond({ ok: true, service: 'communityhero', version: 7 });   // v6: email_sha in the list (Luma ticket match); v7: fixed thank-you to the hero, report to us only
}

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e.postData.contents);
  } catch (err) {
    return respond({ ok: false, error: 'bad json' });
  }
  if (data.website) return respond({ ok: true });            // honeypot -> pretend success

  var brandKey = String(data.brand || '').toLowerCase();
  var brand = BRANDS[brandKey];
  if (!brand) return respond({ ok: false, error: 'bad brand' });
  var ev = normalizeEvent(data.event || {}, brand);
  var s = normalizeReport(data);
  if (s.errors.length) return respond({ ok: false, error: 'invalid', fields: s.errors });

  var attachments = [], shots = Array.isArray(data.shots) ? data.shots.slice(0, MAX_SHOTS) : [];
  for (var i = 0; i < shots.length; i++) {
    var sh = shots[i] || {};
    var blob = decodeImage(sh.b64, photoMime(sh.type, sh.name), s.name + ' - proof ' + (i + 1) + photoExt(sh.type, sh.name));
    if (blob === 'too large') return respond({ ok: false, error: 'image too large' });
    if (blob) attachments.push(blob);
  }
  var totalBytes = attachments.reduce(function (n, b) { return n + b.getBytes().length; }, 0);
  if (totalBytes > MAX_TOTAL_BYTES) return respond({ ok: false, error: 'images too large' });
  var nShots = attachments.length;
  // the hero's card as drawn on the page (v5): attached first; left out rather than failing when it does not fit
  var card = data.card ? decodeImage(data.card.b64, photoMime(data.card.type, 'card.jpg'), s.name + ' - Community Hero card' + photoExt(data.card.type, 'card.jpg')) : null;
  if (card && card !== 'too large' && totalBytes + card.getBytes().length <= MAX_TOTAL_BYTES) attachments.unshift(card); else card = null;

  var from = GmailApp.getAliases().indexOf(brand.from) !== -1 ? brand.from : Session.getEffectiveUser().getEmail();
  var to = TO_USER + '@' + (brand.mail_domain || brand.site);
  var mail = composeReport(s, ev, brand, nShots, !!card), thanks = composeThanks();
  if (data.dry_run) {
    return respond({ ok: true, dry_run: true, subject: mail.subject, from: from, to: to, text: mail.text, html: mail.html, thanks: thanks,
                     attachments: attachments.map(function (b) { return b.getName(); }) });
  }
  if (!dailyBudget()) return respond({ ok: false, error: 'too many today' });

  var options = { name: SENDER_NAME, replyTo: s.email, htmlBody: mail.html };
  if (attachments.length) options.attachments = attachments;
  if (from === brand.from) options.from = brand.from;
  var message = GmailApp.createDraft(to, mail.subject, mail.text, options).send();
  fileThread(message);
  var thanked = sendThanks(thanks, s.email, from, brand);
  snapLog('communityhero', 'sent', { source: 'communityhero-form', brand: brandKey, event: ev.event_name, recipients: thanked ? 2 : 1,
                                     subject: mail.subject, thread: threadOf(message), note: nShots + ' screenshot(s)' });
  recordHero(s, ev, brandKey, data.event || {}, nShots);
  Logger.log('Community hero: %s (%s) for %s -> %s, %d screenshots%s', s.name, s.email, ev.event_name, to, nShots, card ? ' + card' : '');
  return respond({ ok: true });
}

// ---- the emails -------------------------------------------------------------------

// What the typed address gets: the same words every time, nothing from the form.
function composeThanks() {
  return { subject: 'Thank you, Community Hero',
           text: 'Hey!\n\nThanks for being a Community Hero, we got your report.\n\nWe\'ll take a look and get back to you.\n\nMark\n' };
}

function sendThanks(thanks, email, from, brand) {
  try {
    var options = { name: SENDER_NAME };
    if (from === brand.from) options.from = brand.from;
    GmailApp.sendEmail(email, thanks.subject, thanks.text, options);
    return true;
  } catch (err) {
    Logger.log('Report sent, but not the thank-you: ' + err);
    return false;
  }
}

// v5 (2026-09-28): Marek's letter to Anna - "Dear Anna", the hero's details first, then the heroic actions, what is
// attached (their card + screenshots), the ask (paid: confirm the ticket; free event: thank them), signed Mark.
function composeReport(s, ev, brand, nShots, hasCard) {
  var subject = s.name + ' - Community Hero - ' + ev.event_name;
  var firstName = s.name.split(/\s+/)[0];
  var links = s.proof ? s.proof.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean) : [];
  var sorted = classifyLinks(links), did = [], unmatched = sorted.other.slice();
  ACTIONS.forEach(function (a) {
    var act = s.actions[a.key];
    if (!act || !act.done) { unmatched = unmatched.concat(sorted[a.key]); return; }   // links for an unticked action still get listed
    did.push({ text: a.text, links: sorted[a.key] });
  });
  if (s.other) did.push({ text: s.other, links: [] });

  var details = [['Name', s.name], ['Email', s.email], ['Job Title', s.role], ['Company', s.company], ['LinkedIn', s.linkedin]]
    .filter(function (r) { return r[1]; });
  var shotsText = nShots + ' activity screenshot' + (nShots === 1 ? '' : 's');
  var attached = hasCard && nShots ? firstName + "'s Community Hero card and " + shotsText + ' are attached.'
               : hasCard ? firstName + "'s Community Hero card is attached."
               : nShots ? shotsText + (nShots === 1 ? ' is' : ' are') + ' attached.' : '';
  var ask = ev.is_free ? 'Anna, please take a look and send ' + firstName + ' a thank you for the support.'
                       : "Anna, please confirm if it's all good and " + s.name + "'s ticket is accepted.";
  var intro = firstName + ' has gone through the steps of becoming a Community Hero at ' + ev.event_name + '.';
  var lead = s.name + ' has done the following heroic actions to support ' + ev.event_name + ':';

  var text =
    subject + '\n\n' +
    'Dear Anna,\n\n' + intro + '\n\n' +
    details.map(function (r) { return r[0] + ': ' + r[1]; }).join('\n') + '\n\n' +
    lead + '\n' +
    did.map(function (d) { return '- ' + d.text + d.links.map(function (l) { return '\n    ' + l; }).join(''); }).join('\n') + '\n\n' +
    (unmatched.length ? 'Other links:\n' + unmatched.map(function (l) { return '- ' + l; }).join('\n') + '\n\n' : '') +
    (attached ? attached + '\n\n' : '') +
    ask + '\n\n' +
    'With my warm regards,\nMark\n';

  var accent = brand.color || '#333';
  var html =
    '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:#222">' +
    '<h2 style="display:inline-block;background:' + accent + ';color:#fff;font-size:20px;margin:0 0 18px;padding:6px 12px;border-radius:4px">' + esc(subject) + '</h2>' +
    '<p style="margin:0 0 10px">Dear Anna,</p>' +
    '<p style="margin:0 0 14px">' + esc(firstName) + ' has gone through the steps of becoming a Community Hero at <a href="' + esc(ev.event_url) + '">' + esc(ev.event_name) + '</a>.</p>' +
    '<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;max-width:640px;margin:0 0 16px">' +
    details.map(function (r) {
      var v = /Email$/.test(r[0]) ? '<a href="mailto:' + esc(r[1]) + '">' + esc(r[1]) + '</a>' : /LinkedIn$/.test(r[0]) ? '<a href="' + esc(r[1]) + '">' + esc(r[1]) + '</a>' : esc(r[1]);
      return '<tr><td style="color:' + accent + ';font-weight:bold;padding:4px 18px 4px 0;vertical-align:top;white-space:nowrap">' + r[0] + '</td><td style="padding:4px 0;vertical-align:top">' + v + '</td></tr>';
    }).join('') +
    '</table>' +
    '<p style="margin:0 0 10px"><b>' + esc(s.name) + '</b> has done the following heroic actions to support ' + esc(ev.event_name) + ':</p>' +
    '<ul style="margin:0 0 18px;padding-left:20px">' + did.map(function (d) {
      return '<li style="margin:3px 0">' + esc(d.text) + (d.links.length ? '<ul style="margin:2px 0 4px;padding-left:18px">' + d.links.map(function (l) { return '<li style="margin:2px 0">' + linkify(esc(l)) + '</li>'; }).join('') + '</ul>' : '') + '</li>';
    }).join('') + '</ul>' +
    (unmatched.length ? '<p style="margin:0 0 6px;color:' + accent + ';font-weight:bold">Other links</p><ul style="margin:0 0 18px;padding-left:20px">' +
      unmatched.map(function (l) { return '<li style="margin:3px 0">' + linkify(esc(l)) + '</li>'; }).join('') + '</ul>' : '') +
    (attached ? '<p style="margin:0 0 14px">' + esc(attached) + '</p>' : '') +
    '<p style="margin:0 0 14px">' + esc(ask) + '</p>' +
    '<p style="margin:0">With my warm regards,<br>Mark</p></div>';
  return { subject: subject, text: text, html: html };
}

function linkify(t) {
  return t.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1">$1</a>');
}

// ---- validation -------------------------------------------------------------------

function normalizeReport(d) {
  var s = {
    name:     clean(d.name, LIMITS.name).replace(/[\\\/:*?"<>|]/g, ''),   // also used in attachment file names
    email:    clean(d.email, LIMITS.email).toLowerCase(),
    company:  clean(d.company, LIMITS.company),
    role:     clean(d.role, LIMITS.role),
    linkedin: clean(d.linkedin, LIMITS.linkedin),
    why:      clean(d.why, LIMITS.why),
    other:    clean(d.other, LIMITS.other),
    proof:    cleanMultiline(d.proof, LIMITS.proof),
    consent:  d.consent === true || d.consent === 'yes',
    actions:  {},
    errors:   []
  };
  var raw = (d.actions && typeof d.actions === 'object') ? d.actions : {};
  var any = false;
  ACTIONS.forEach(function (a) {
    var v = raw[a.key] || {};
    s.actions[a.key] = { done: v.done === true, detail: clean(v.detail, LIMITS.detail) };
    if (v.done === true) any = true;
  });
  if (!s.consent) s.errors.push('consent');
  if (!s.name) s.errors.push('name');
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(s.email)) s.errors.push('email');
  if (s.linkedin && !/^https?:\/\/(www\.)?linkedin\.com\/.+/i.test(s.linkedin)) s.errors.push('linkedin');
  if (!any && !s.other) s.errors.push('actions');
  return s;
}

function normalizeEvent(raw, brand) {
  var slug = /^[a-z0-9-]{3,60}$/.test(String(raw.slug || '')) ? String(raw.slug) : '';
  var site = 'https://' + brand.site + '/';
  var url = clean(raw.event_url, 300);
  var okUrl = /^https:\/\/(www\.)?/.test(url) && url.replace(/^https:\/\/(www\.)?/, '').indexOf(brand.site + '/') === 0;
  return {
    brand_name: clean(raw.brand_name, 40) || brand.site.replace(/\.[a-z]+$/, ''),
    event_name: clean(raw.event_name, 80) || (clean(raw.brand_name, 40) + ' ' + clean(raw.city, 60)).trim() || brand.site,
    event_url:  okUrl ? url.replace(/\/?$/, '/') : site + (slug ? slug + '/' : ''),
    is_free:    raw.is_free === true                  // free event: the email asks Anna to thank the hero, not confirm a ticket
  };
}

var IMAGE_TYPES = { 'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp', 'image/heic': '.heic', 'image/heif': '.heif', 'image/gif': '.gif', 'image/tiff': '.tif' };

function photoExt(type, name) {
  type = String(type || '').toLowerCase();
  if (IMAGE_TYPES[type]) return IMAGE_TYPES[type];
  var m = /\.([a-z0-9]{2,5})$/i.exec(String(name || ''));
  return m ? '.' + m[1].toLowerCase().replace(/^jpeg$/, 'jpg') : '.png';
}
function photoMime(type, name) {
  type = String(type || '').toLowerCase();
  if (IMAGE_TYPES[type]) return type;
  var ext = photoExt(type, name);
  for (var k in IMAGE_TYPES) if (IMAGE_TYPES[k] === ext) return k;
  return 'application/octet-stream';
}

// base64 -> Blob; returns null when empty, 'too large' when over the cap
function decodeImage(b64, mime, filename) {
  b64 = String(b64 || '').replace(/^data:[^,]*,/, '').replace(/\s+/g, '');
  if (!b64) return null;
  if (b64.length * 3 / 4 > MAX_IMAGE_BYTES) return 'too large';
  try {
    return Utilities.newBlob(Utilities.base64Decode(b64), mime, filename);
  } catch (err) {
    return null;
  }
}

// ---- the heroes sheet -----------------------------------------------------------------
// One spreadsheet, created on first use and remembered in COMMUNITYHERO_SHEET_ID. Never cleared by code.
// "approved" is for Anna: type yes once the ticket is confirmed, the status page shows a tick.

var HERO_COLUMNS = ['timestamp', 'brand', 'event_slug', 'event_name', 'city', 'event_date', 'name', 'email', 'company', 'linkedin',
                    'linkedin_post', 'social_post', 'community', 'invites', 'other', 'proof_links', 'screenshots', 'approved'];

function heroSheet() {
  var id = props().getProperty('COMMUNITYHERO_SHEET_ID'), ss = null;
  if (id) { try { ss = SpreadsheetApp.openById(id); } catch (err) { ss = null; } }
  if (!ss) {
    ss = SpreadsheetApp.create('Community heroes');
    ss.getSheets()[0].appendRow(HERO_COLUMNS);
    props().setProperty('COMMUNITYHERO_SHEET_ID', ss.getId());
    Logger.log('Created the heroes sheet: ' + ss.getUrl());
  }
  return ss.getSheets()[0];
}

function recordHero(s, ev, brandKey, rawEvent, nShots) {
  try {
    var a = s.actions, all = s.proof ? s.proof.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean) : [], sorted = classifyLinks(all);
    var mark = function (k) { return a[k] && a[k].done ? (sorted[k][0] || 'yes') : ''; };   // first matching link, else yes
    var links = all.join(' | ');
    heroSheet().appendRow([new Date().toISOString(), brandKey, clean(rawEvent.slug, 60), ev.event_name, clean(rawEvent.city, 60), clean(rawEvent.date, 40),
                           s.name, s.email, s.company, s.linkedin, mark('linkedin'), mark('social'), mark('community'), mark('invites'), s.other, links, nShots, '']);
  } catch (err) {
    Logger.log('Sent, but could not record the hero row: ' + err);
  }
}

// Rows for the status build, without the email column. Dates come back as ISO strings.
function listHeroes() {
  var values = heroSheet().getDataRange().getValues(), rows = [];
  for (var i = 1; i < values.length; i++) {
    var v = values[i];
    if (!v[0] || !v[6]) continue;
    rows.push({ ts: v[0] instanceof Date ? v[0].toISOString() : String(v[0]), brand: String(v[1]), slug: String(v[2]), event: String(v[3]),
                city: String(v[4]), date: v[5] instanceof Date ? Utilities.formatDate(v[5], 'UTC', 'MMMM d, yyyy') : String(v[5]),
                name: String(v[6]), email_sha: sha256hex(v[7]), company: String(v[8]), linkedin: String(v[9]),
                linkedin_post: String(v[10]), social_post: String(v[11]), community: String(v[12]), invites: String(v[13]), other: String(v[14]),
                proof: String(v[15]), screenshots: Number(v[16]) || 0, approved: /^\s*(yes|y|true|ok|1)\s*$/i.test(String(v[17])) });
  }
  return rows;
}

// SHA-256 of the lowercased email (v6, 2026-09-28): the status build hashes each Luma guest's email the same way to
// read the hero's ticket status from Luma. The email itself never leaves the sheet.
function sha256hex(email) {
  var e = String(email == null ? '' : email).trim().toLowerCase();
  if (!e) return '';
  var bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, e, Utilities.Charset.UTF_8);
  return bytes.map(function (b) { var h = ((b + 256) % 256).toString(16); return h.length < 2 ? '0' + h : h; }).join('');
}

// ---- filing, budget, helpers (same conventions as the other form scripts) ------------

function fileThread(message) {
  try {
    var thread = message.getThread();
    thread.moveToInbox();
    thread.markUnread();
    thread.markImportant();
    var label = GmailApp.getUserLabelByName(LEAD_LABEL) || GmailApp.createLabel(LEAD_LABEL);
    thread.addLabel(label);
  } catch (err) {
    Logger.log('Sent, but could not file the thread: ' + err);
  }
}

function props() { return PropertiesService.getScriptProperties(); }

function dailyBudget() {
  var today = Utilities.formatDate(new Date(), 'UTC', 'yyyy-MM-dd');
  var d = readJson('COMMUNITYHERO_DAILY');
  if (d.day !== today) d = { day: today, count: 0 };
  if (d.count + 1 > DAILY_MAX) return false;
  d.count += 1;
  props().setProperty('COMMUNITYHERO_DAILY', JSON.stringify(d));
  return true;
}

function readJson(key) {
  try { return JSON.parse(props().getProperty(key) || '{}') || {}; } catch (e) { return {}; }
}
function respond(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function clean(v, max) {
  return String(v == null ? '' : v).replace(/[\x00-\x1f\x7f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
}
function cleanMultiline(v, max) {
  return String(v == null ? '' : v).replace(/\r\n?/g, '\n').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+/g, ' ')
    .replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim().slice(0, max);
}
function esc(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// ---- editor test: composes without sending (dry run) -------------------------------
function testCommunityHero() {
  var tiny = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';
  var e = { postData: { contents: JSON.stringify({
    dry_run: true, brand: 'sreday', consent: true,
    name: 'Test Hero', email: 'hello@sreday.com', company: 'Example Ltd', role: 'Test Engineer',
    linkedin: 'https://www.linkedin.com/in/test-hero/', why: 'I want to see how other teams run agents in production',
    actions: { linkedin: { done: true, detail: '' }, social: { done: false, detail: '' }, community: { done: true, detail: '' }, invites: { done: true, detail: '' } },
    other: 'Mentioned it in our team standup', proof: 'https://www.linkedin.com/posts/test-hero_sreday\nhttps://bsky.app/profile/test-hero/post/1\nhttps://example.com/thread',
    shots: [{ b64: tiny, type: 'image/png', name: 'slack.png' }], card: { b64: tiny, type: 'image/png' },
    event: { brand: 'sreday', brand_name: 'SREday', slug: '2026-london-q3', event_name: 'SREday London 2026 Q3', city: 'London', date: 'September 24, 2026', event_url: 'https://www.sreday.com/2026-london-q3/' }
  }) } };
  Logger.log(doPost(e).getContent());
  Logger.log('Sheet: ' + heroSheet().getParent().getUrl() + ' (' + listHeroes().length + ' rows)');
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
  snapLog('communityhero', 'checked', { source: 'communityhero-form' });
}
