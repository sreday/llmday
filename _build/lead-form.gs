/**
 * Sponsor lead form backend - Google Apps Script web app.
 *
 * Receives the JSON posted by the "Email us" form on the home page (home/_templates/index.html)
 * and sends ONE email To the sponsor with the brand inbox in Cc, so the thread is open for both
 * sides straight away. Reply-all keeps everyone on it.
 * The thread is moved to the Inbox as unread + important under the "Sponsor leads" label, because a
 * message sent from this account would otherwise only show up (read) in "Sent".
 *
 * Deploy (one-time, from the Google account that sends as mark@llmday.com / mark@sreday.com):
 *   1. https://script.google.com -> New project -> paste this file -> save as "Sponsor lead form".
 *   2. Deploy -> New deployment -> type "Web app" -> Execute as: Me -> Who has access: Anyone.
 *   3. Authorise the Gmail scope when prompted, copy the .../exec URL.
 *   4. Put that URL into home/metadata.yml -> lead_form_url (and the sisters' metadata when propagating).
 *   Re-deploy after editing: Deploy -> Manage deployments -> edit -> new version (the URL stays the same).
 *
 * The same deployment serves all three brands: the form sends `brand` and BRANDS picks inbox + alias.
 * Conf42 (conf42.com/sponsor, 2026-12-13) shares it too, kept apart from the in-person brands: its own inbox, its own
 * booking link, and its form sends only the conference "Conf42" (no brand or region picker).
 */

var BRANDS = {
  llmday: { inbox: 'hello@llmday.com', from: 'mark@llmday.com', site: 'llmday.com' },
  sreday: { inbox: 'hello@sreday.com', from: 'mark@sreday.com', site: 'sreday.com' },
  platformday: { inbox: 'hello@platformday.com', from: 'mark@platformday.com', site: 'platformday.com' },
  // PEC shares this deployment; no mark@promptengineering.rocks alias exists, so it sends from the LLMday alias
  pec:         { inbox: 'hello@promptengineering.rocks', from: 'mark@llmday.com', site: 'promptengineering.rocks' },
  conf42:      { inbox: 'mark@conf42.com', from: 'mark@conf42.com', site: 'conf42.com', calendly: 'https://calendly.com/mark-conf42/30-sponsor-partner' }
};
var ALLOWED_INTERESTS = ['Sponsor', 'Host', 'Partner'];
var ALLOWED_BRANDS = ['LLMday', 'SREday', 'PLATFORMday', 'Prompt Engineering Conference', 'Conf42'];
var ALLOWED_REGIONS = ['US', 'UK', 'EU', 'ASIA', 'Middle East & Africa', 'LATAM'];
var ALLOWED_BUDGETS = ['No budget', 'Under $1K', '$1K-5K', '$5K-10K', '$10K-25K', '$25K+',
                       '$10K+'];   // $10K+ = the old top chip, still accepted from pages opened before the split
var INTEREST_WORDS = { Sponsor: 'Sponsoring', Host: 'Hosting', Partner: 'Partnering' };
var CALENDLY_URL = 'https://calendly.com/sreday/30min';
var SENDER_NAME = 'Mark Pawlikowski';
var LEAD_LABEL = 'Sponsor leads'; // Gmail label the lead threads are filed under (created on first use)

function doGet() {
  return respond({ ok: true, service: 'sponsor-lead-form' });
}

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e.postData.contents);
  } catch (err) {
    return respond({ ok: false, error: 'bad json' });
  }

  // Honeypot filled in -> a bot. Pretend success, send nothing.
  if (data.website) return respond({ ok: true });

  var brandKey = String(data.brand || '').toLowerCase();
  var brand = BRANDS[brandKey] || BRANDS.llmday;
  var name = clean(data.name, 80);
  var company = clean(data.company, 120);
  var email = clean(data.email, 254).toLowerCase();
  var interests = pick(data.interests, ALLOWED_INTERESTS);
  var brands = pick(data.brands, ALLOWED_BRANDS);
  // Conf42 stays separate: its form is only ever about Conf42, and no other form can add it
  if (brandKey === 'conf42') brands = ['Conf42'];
  else brands = brands.filter(function (b) { return b !== 'Conf42'; });
  var calendly = brand.calendly || CALENDLY_URL;
  var regions = pick(data.regions, ALLOWED_REGIONS);
  var budget = ALLOWED_BUDGETS.indexOf(data.budget) !== -1 ? data.budget : '';
  var source = sourceFromPage(clean(data.page, 300));
  var consent = data.consent === true;
  // /sponsor/ page only (optional, older forms and pages do not send them): the chosen event and the stated goal.
  // event = event folder code ('2027-london-q1') or 'any'; event_name = the dropdown's own text for that event.
  var eventCode = /^[a-z0-9-]{1,60}$/.test(String(data.event || '')) ? String(data.event) : '';
  var eventName = clean(data.event_name, 160);
  var eventLine = !eventCode ? '' : eventCode === 'any' ? 'Not sure yet, or several events'
                : (eventName ? eventName + ' (' + eventCode + ')' : eventCode);
  var goal = clean(data.goal, 160);

  // Everything is mandatory: the form enforces it, this is the backstop.
  if (!name || !company || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ||
      !interests.length || !brands.length || !budget || !consent) {   // regions optional: the PEC form has no region picker
    return respond({ ok: false, error: 'invalid fields' });
  }

  var firstName = name.split(/\s+/)[0];
  // 'Sponsoring' / 'Hosting' / 'Sponsoring and potentially also Hosting' (bold words in the HTML version)
  var words = interests.map(function (i) { return INTEREST_WORDS[i]; });
  // 'Sponsoring' / 'Sponsoring and potentially also Hosting' / 'Sponsoring and potentially also Hosting and Partnering'
  var interestPhrase = words[0] + (words.length > 1 ? ' and potentially also ' + joinProse(words.slice(1)) : '');
  var bold = words.map(function (w) { return '<b>' + w + '</b>'; });
  var interestHtml = bold[0] + (bold.length > 1 ? ' and potentially also ' + joinProse(bold.slice(1)) : '');

  var subject = company + ' <> ' + brands.join(', ');

  var confLabel = brands.length > 1 ? 'Conferences' : 'Conference';
  var intro = 'Hey ' + firstName + ',' + '\n\n' +
    'Thank you for submitting the form, here\'s what we\'re working with:' + '\n\n';
  var lines = [
    confLabel + ': ' + brands.join(', '),
    'Regions: ' + (regions.length ? regions.join(', ') : 'n/a'),
    'Budget: ' + budget,
    'Sender\'s email: ' + email,
    'Form sent from: ' + source
  ];
  if (brandKey === 'conf42') lines.splice(1, 1);   // online conference, its form has no region picker: no Regions line
  // Event and Goal get their own lines, right under the conference line (only when the form sent them)
  var extra = [];
  if (eventLine) extra.push('Event: ' + eventLine);
  if (eventLine) extra.push('Goal: ' + (goal || 'not given'));
  else if (goal) extra.push('Goal: ' + goal);
  lines.splice.apply(lines, [1, 0].concat(extra));
  var outro = '\n\nMark will reply and share the ' + (brandKey === 'conf42' ? 'Conf42 prospectus' : 'relevant prospectuses') + ' soon.' + '\n\n' +
    'In the meantime, you can schedule a quick call here: ' + calendly + '\n\n' +
    'Best,' + '\n' + 'Mark';

  // plain-text version (fallback for clients that do not render HTML)
  var body =
    intro +
    name + ' from ' + company + ' would like to learn more about ' + interestPhrase + ':' + '\n\n' +
    lines.join('\n') +
    outro;

  // HTML version: same text, interest words in bold
  var htmlBody =
    '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:#111">' +
    nl2br(esc(intro)) +
    '<b>' + esc(name) + '</b> from <b>' + esc(company) + '</b> would like to learn more about ' + interestHtml + ':<br><br>' +
    lines.map(esc).join('<br>') +
    nl2br(esc(outro)).replace(esc(calendly), '<a href="' + calendly + '">' + calendly + '</a>') +
    '</div>';

  // Sponsor in To, brand inbox in Cc: a plain Reply from Mark then goes to the sponsor and
  // Reply-all keeps hello@ on the thread (set Gmail's default reply behaviour to Reply all).
  var options = { name: SENDER_NAME, cc: brand.inbox, htmlBody: htmlBody };
  // Send from the brand alias when this account has it configured ("Send mail as"); otherwise the
  // primary address is used. getAliases() never lists the primary address, so that case falls through.
  if (GmailApp.getAliases().indexOf(brand.from) !== -1) options.from = brand.from;
  // Conf42 without its alias here: the sponsor's reply still goes to the Conf42 address, not to this account's
  else if (brandKey === 'conf42') options.replyTo = brand.inbox;

  // Send via a draft so we get the message back: a mail sent from this very account would otherwise
  // sit read-only in "Sent". Pull its thread into the Inbox, unread + important, under a label.
  var message = GmailApp.createDraft(email, subject, body, options).send();
  snapLog('lead-form', 'sent', { source: 'lead-form', brand: brandKey, event: eventCode && eventCode !== 'any' ? eventCode : brands.join(', '), recipients: 2, subject: subject,
                                 thread: threadOf(message), note: 'from ' + source });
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
  Logger.log('Lead sent: %s <%s> (%s) -> %s [%s / %s / %s / %s]', name, email, company, brand.inbox,
             interests.join('+'), brands.join('+'), regions.join('+'),
             budget + ' from ' + source + (eventLine ? ' / event ' + eventLine : '') + (goal ? ' / goal ' + goal : ''));
  return respond({ ok: true });
}

// ---- helpers -------------------------------------------------------------

function respond(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// Trim, collapse whitespace, strip control characters, cap the length.
function clean(v, max) {
  return String(v == null ? '' : v).replace(/[\x00-\x1f\x7f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
}

// Minimal HTML escaping for user-supplied strings in the HTML body
function esc(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function nl2br(v) {
  return String(v).replace(/\n/g, '<br>');
}

// Keep only allowed values, in the allowed list's order, without duplicates.
function pick(values, allowed) {
  if (!Array.isArray(values)) return [];
  return allowed.filter(function (a) { return values.indexOf(a) !== -1; });
}

// Page URL the form was submitted from -> clean origin for the email:
// 'https://www.llmday.com/#sponsor' -> 'https://llmday.com/', '.../2026-nyc-q4/index.html?x' -> 'https://llmday.com/2026-nyc-q4/'
function sourceFromPage(url) {
  var m = /^https?:\/\/([^\/?#]+)([^?#]*)/.exec(url || '');
  if (!m) return 'unknown';
  var host = m[1].toLowerCase().replace(/^www\./, '');
  var path = (m[2] || '/').replace(/index\.html$/, '');
  if (!path) path = '/';
  return 'https://' + host + path;
}

// ['A'] -> 'A'; ['A','B'] -> 'A and B'; ['A','B','C'] -> 'A, B and C'
function joinProse(arr) {
  if (arr.length <= 1) return arr.join('');
  return arr.slice(0, -1).join(', ') + ' and ' + arr[arr.length - 1];
}

// Run from the editor to test without the website: sends a real email to the inbox only (sponsor = inbox).
function testLead() {
  var e = { postData: { contents: JSON.stringify({
    name: 'Anna Kowalska', email: 'hello@llmday.com', company: 'Chainguard',
    interests: ['Sponsor', 'Host'], brands: ['LLMday', 'SREday'], regions: ['EU'], budget: '$5K-10K', consent: true,
    brand: 'llmday', page: 'https://www.llmday.com/2026-san-francisco-q4/?v=2#sponsors'
  }) } };
  Logger.log(doPost(e).getContent());
}

// Same, as the /sponsor/ page sends it (event + goal as their own fields). Real email to the inbox only.
function testSponsorPageLead() {
  var e = { postData: { contents: JSON.stringify({
    name: 'Test Lead', email: 'hello@llmday.com', company: 'TEST - ignore',
    interests: ['Sponsor'], brands: ['LLMday'], regions: ['UK'], budget: '$5K-10K', consent: true,
    event: '2027-london-q1', event_name: 'LLMday London 2027 (test)', goal: 'a talk and leads', prefilled: false,
    brand: 'llmday', page: 'https://llmday.com/sponsor/2027-london-q1/a-talk-and-leads'
  }) } };
  Logger.log(doPost(e).getContent());
}

// Same, as conf42.com/sponsor sends it (no brand or region picker). Real email to the Conf42 inbox only.
function testConf42Lead() {
  Logger.log('mark@conf42.com is a send-as alias here: %s', GmailApp.getAliases().indexOf('mark@conf42.com') !== -1);
  var e = { postData: { contents: JSON.stringify({
    name: 'Test Lead', email: 'mark@conf42.com', company: 'TEST - ignore',
    interests: ['Sponsor'], brands: ['Conf42'], regions: [], budget: '$5K-10K', consent: true,
    brand: 'conf42', page: 'https://www.conf42.com/sponsor'
  }) } };
  Logger.log(doPost(e).getContent());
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
  snapLog('lead-form', 'checked', { source: 'lead-form' });
}
