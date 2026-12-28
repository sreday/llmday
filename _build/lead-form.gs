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
  return respond({ ok: true, service: 'sponsor-lead-form', kinds: ['lead', 'ambassador'], nominations: 4, leads: 5 });
}

// ---- limits (2026-12-15) ---------------------------------------------------
// Anyone can call this address, so every route that sends mail is counted. Hour and day counts live in the script
// properties (they survive between runs), the per-address count in the cache (6 hours). All under the script lock,
// so a burst of calls at the same moment cannot slip past the count.
var FORM_LIMITS  = { hour: 10, day: 40,  perAddress: 3 };   // the form on the sites
var AGENT_LIMITS = { hour: 5,  day: 20,  perAddress: 1, perDomain: 2, perDomainDay: 2 };   // enquiries sent by a person's AI assistant
// One company in one UTC day (Marek 2026-12-15: "2 people from the same company within 24h is quite the max", "block off
// 6th attempt from the same domain in the same day - it's a clear swarming scenario"): 2 enquiries go through, and from
// the 6th request the domain is refused until the next day, before anything else is counted.
var DOMAIN_ATTEMPTS_PER_DAY = 5, DOMAINS_TRACKED = 150;
// Junk is refused BEFORE it is counted, so it cannot use up the allowance of real enquiries:
//   - the address's domain must be able to receive mail (one DNS lookup, remembered for 6 hours);
//   - the assistant route wants a work address: free mailboxes are pointed to the form;
//   - the assistant route takes 2 enquiries per company domain per day, and refuses a domain from its 6th request of the day.
var FREE_MAIL = /^(gmail|googlemail|yahoo|ymail|rocketmail|hotmail|outlook|live|msn|icloud|me|mac|aol|proton|protonmail|pm|gmx|mail|email|yandex|qq|163|126|zoho|hey|fastmail|tutanota|tuta|duck|mailinator|guerrillamail|yopmail|tempmail|sharklasers)\.[a-z.]{2,10}$/;
var DNS_MAX_PER_HOUR = 1000;   // lookups; past that the answer is 'unknown'

// Can this domain receive mail? 'yes' | 'no' | 'unknown' (lookup not available or over DNS_MAX_PER_HOUR)
function mailDomain(domain) {
  try {
    domain = String(domain || '').toLowerCase();
    if (!/^[a-z0-9.-]{3,200}$/.test(domain) || domain.indexOf('..') !== -1) return 'no';
    var cache = CacheService.getScriptCache(), key = 'mx:' + domain;
    var hit = cache.get(key);
    if (hit === 'yes' || hit === 'no') return hit;
    var hourKey = 'mxn:' + Utilities.formatDate(new Date(), 'UTC', 'yyyyMMddHH');
    var n = parseInt(cache.get(hourKey) || '0', 10) || 0;
    if (n >= DNS_MAX_PER_HOUR) return 'unknown';
    cache.put(hourKey, String(n + 1), 3900);
    var r = UrlFetchApp.fetch('https://dns.google/resolve?type=MX&name=' + encodeURIComponent(domain), { muteHttpExceptions: true });
    if (r.getResponseCode() !== 200) return 'unknown';
    var j = JSON.parse(r.getContentText());
    if (j.Status !== 0 && j.Status !== 3) return 'unknown';
    // an MX answer that is not the "no mail here" record ('0 .')
    var ok = j.Status === 0 && (j.Answer || []).some(function (a) { return a.type === 15 && !/^\d+\s+\.$/.test(String(a.data)); });
    cache.put(key, ok ? 'yes' : 'no', 21600);
    return ok ? 'yes' : 'no';
  } catch (err) {
    Logger.log('Mail domain check not available: ' + err);
    return 'unknown';
  }
}
var AGENT_BRAND_NAMES = { llmday: 'LLMday', sreday: 'SREday', platformday: 'PLATFORMday', pec: 'Prompt Engineering Conference', conf42: 'Conf42' };

// 'ok' (counted, go ahead) | 'repeat' (this address already had its share: answer ok, send nothing) | 'busy' (over the limit)
// failOpen: what to do when the lock or the storage is not available: the form still sends, the assistant route does not.
function sendGate(kind, email, limits, failOpen) {
  var lock;
  try {
    lock = LockService.getScriptLock();
    if (!lock.tryLock(15000)) return failOpen ? 'ok' : 'busy';
  } catch (err) {
    return failOpen ? 'ok' : 'busy';
  }
  try {
    var now = new Date();
    var day = Utilities.formatDate(now, 'UTC', 'yyyyMMdd'), hour = Utilities.formatDate(now, 'UTC', 'yyyyMMddHH');
    var cache = CacheService.getScriptCache(), props = PropertiesService.getScriptProperties();
    // one mailbox = one address: 'Jo+x@Site.com' and 'jo@site.com' count together
    var who = String(email).toLowerCase().replace(/\+[^@]*@/, '@').slice(0, 200);
    var whoKey = 'gate:' + kind + ':' + who;
    var w = parseInt(cache.get(whoKey) || '0', 10) || 0;
    if (w >= limits.perAddress) return 'repeat';
    var domKey = 'gate:' + kind + ':dom:' + who.split('@').pop(), dn = 0;
    if (limits.perDomain) {
      dn = parseInt(cache.get(domKey) || '0', 10) || 0;
      if (dn >= limits.perDomain) return 'busy';
    }
    var sentTable = null, domName = who.split('@').pop().slice(0, 100);
    if (limits.perDomainDay) {
      sentTable = dayTable(props, 'gate_' + kind + '_domain_sent', day);
      if (dayCount(sentTable, domName) >= limits.perDomainDay) return 'busy';
    }
    var h = countOf(props.getProperty('gate_' + kind + '_hour'), hour), d = countOf(props.getProperty('gate_' + kind + '_day'), day);
    if (h >= limits.hour || d >= limits.day) return 'busy';
    if (sentTable && (dayCount(sentTable, domName) || Object.keys(sentTable.n).length < DOMAINS_TRACKED)) {
      sentTable.n[domName] = dayCount(sentTable, domName) + 1;
      props.setProperty('gate_' + kind + '_domain_sent', JSON.stringify(sentTable));
    }
    props.setProperty('gate_' + kind + '_hour', hour + ':' + (h + 1));
    props.setProperty('gate_' + kind + '_day', day + ':' + (d + 1));
    cache.put(whoKey, String(w + 1), 21600);
    if (limits.perDomain) cache.put(domKey, String(dn + 1), 21600);
    return 'ok';
  } catch (err) {
    Logger.log('Limit check not available: ' + err);
    return failOpen ? 'ok' : 'busy';
  } finally {
    try { lock.releaseLock(); } catch (err2) {}
  }
}

// '2026121514:3' read in hour '2026121514' -> 3; any other hour, or nothing stored -> 0
// A small table kept for one UTC day in the script properties: { day: 'yyyyMMdd', n: { key: count } }.
function dayTable(props, name, day) {
  try {
    var t = JSON.parse(props.getProperty(name) || 'null');
    if (t && typeof t === 'object' && t.day === day && t.n && typeof t.n === 'object') return t;
  } catch (err) {}
  return { day: day, n: {} };
}
function dayCount(table, key) {
  return Object.prototype.hasOwnProperty.call(table.n, key) ? (parseInt(table.n[key], 10) || 0) : 0;
}
// Counts this request against its company domain. 'swarm' from the 6th request of the UTC day on, else 'ok'.
function domainAttempt(domain) {
  var lock;
  try {
    lock = LockService.getScriptLock();
    if (!lock.tryLock(15000)) return 'ok';               // the send limits below still fail closed
  } catch (err) {
    return 'ok';
  }
  try {
    var props = PropertiesService.getScriptProperties();
    var day = Utilities.formatDate(new Date(), 'UTC', 'yyyyMMdd'), key = String(domain).toLowerCase().slice(0, 100);
    var table = dayTable(props, 'gate_agent_domain_tries', day), n = dayCount(table, key);
    if (n > DOMAIN_ATTEMPTS_PER_DAY) return 'swarm';     // already refused today: nothing left to write
    if (!n && Object.keys(table.n).length >= DOMAINS_TRACKED) return 'ok';
    table.n[key] = n + 1;
    props.setProperty('gate_agent_domain_tries', JSON.stringify(table));
    return n + 1 > DOMAIN_ATTEMPTS_PER_DAY ? 'swarm' : 'ok';
  } catch (err) {
    Logger.log('Domain count not available: ' + err);
    return 'ok';
  } finally {
    try { lock.releaseLock(); } catch (err2) {}
  }
}

function countOf(stored, stamp) {
  var m = /^(\d+):(\d+)$/.exec(String(stored || ''));
  return m && m[1] === stamp ? parseInt(m[2], 10) : 0;
}

// An enquiry sent by a person's AI assistant on their word (Marek 2026-12-15: "if they have the user's data then just
// make them ask: do you want me to reach out to the organizer?"). A POST like the form's, with agent: true; documented
// in each site's llms.txt. POST only: a crawler that follows links cannot set it off. Differences from the form:
//   - the mail goes ONLY to the brand inbox, never to the address in the request (so this route cannot be used to send
//     mail to strangers); Reply-To is the person, so Mark's reply reaches them;
//   - no budget, interests or region: name, work email, company and consent: true are enough;
//   - AGENT_LIMITS: a few an hour, one per address; a repeat answers ok without sending;
//   - the example values from the documentation are refused.
function agentLead(q) {
  var brandKey = String(q.brand || '').toLowerCase();
  var brand = BRANDS.hasOwnProperty(brandKey) ? BRANDS[brandKey] : null;
  var name = clean(q.name, 80), company = clean(q.company, 120), email = clean(q.email, 254).toLowerCase();
  var goal = clean(q.goal, 300);
  var eventCode = /^[a-z0-9-]{1,60}$/.test(String(q.event || '')) ? String(q.event) : '';
  if (!brand || !name || !company || !/^[^\s@<>,;"]+@[^\s@<>,;"]+\.[^\s@<>,;"]+$/.test(email)) {
    return respond({ ok: false, error: 'invalid fields', needs: 'agent: true, brand (sreday, llmday, platformday, pec or conf42), name, email, company, consent: true; optional: event, goal' });
  }
  if (q.consent !== true) {
    return respond({ ok: false, error: 'consent missing', needs: 'consent: true, once the person has agreed that their name, email and company are sent to the organiser' });
  }
  if (/@example\.(com|org|net)$/.test(email) || /^example\b/i.test(company) || /^(jane|john) doe$/i.test(name)) {
    return respond({ ok: false, error: 'example values', needs: 'the person\'s own name, work email and company' });
  }
  var calendly = brand.calendly || CALENDLY_URL;
  var other = 'Please use the form on https://' + brand.site + '/ or book a call: ' + calendly;
  var domain = email.split('@').pop();
  if (FREE_MAIL.test(domain)) return respond({ ok: false, error: 'work email needed', message: 'Not sent: this route takes a work email address. ' + other });
  var mx = mailDomain(domain);
  if (mx === 'no') return respond({ ok: false, error: 'email domain', message: 'Not sent: ' + domain + ' cannot receive mail, so the organiser could not reply. Check the address.' });
  if (mx === 'unknown') return respond({ ok: false, error: 'busy', message: 'Not sent. ' + other });
  if (domainAttempt(domain) === 'swarm') return respond({ ok: false, error: 'busy', message: 'Not sent. ' + other });
  var gate = sendGate('agent', email, AGENT_LIMITS, false);
  if (gate === 'busy') {
    return respond({ ok: false, error: 'busy', message: 'Not sent. ' + other });
  }
  var done = { ok: true, sent: true, message: 'The enquiry reached the organiser. Mark replies to ' + email +
               ' with the sponsorship prospectus (packages and prices). To talk sooner: ' + calendly };
  if (gate === 'repeat') return respond(done);

  var brandName = AGENT_BRAND_NAMES[brandKey];
  var subject = company + ' <> ' + brandName + ' (via AI assistant)';
  var lines = ['Conference: ' + brandName];
  if (eventCode) lines.push('Event: ' + eventCode);
  lines.push('Goal: ' + (goal || 'not given'));
  lines.push('Name: ' + name);
  lines.push('Company: ' + company);
  lines.push('Sender\'s email: ' + email);
  lines.push('Sent by: the person\'s AI assistant, with their consent (no budget asked)');
  var body = name + ' from ' + company + ' asked their AI assistant to reach out about sponsoring:\n\n' + lines.join('\n') +
    '\n\nReply to this mail to answer them (Reply-To is their address) and share the prospectus.';
  var options = { name: SENDER_NAME, replyTo: email };
  if (GmailApp.getAliases().indexOf(brand.from) !== -1) options.from = brand.from;
  var message = GmailApp.createDraft(brand.inbox, subject, body, options).send();
  snapLog('lead-form', 'sent', { source: 'lead-form', brand: brandKey, event: eventCode || brandName, recipients: 1, subject: subject,
                                 thread: threadOf(message), note: 'via AI assistant' });
  try {
    var thread = message.getThread();
    thread.moveToInbox();
    thread.markUnread();
    thread.markImportant();
    thread.addLabel(GmailApp.getUserLabelByName(LEAD_LABEL) || GmailApp.createLabel(LEAD_LABEL));
  } catch (err) {
    Logger.log('Sent, but could not file the thread: ' + err);
  }
  Logger.log('Agent lead: %s (%s) -> %s [event %s]', company, brandKey, brand.inbox, eventCode || '-');
  return respond(done);
}

// "Nominate an Ambassador" on the three front pages (home/_templates/_nominate_form.html, Marek 2026-12-27). Checked for GDPR the
// same day. Two mails at most:
//   1. the whole nomination, to the brand inbox only; Reply-To is the person who sent it;
//   2. when somebody else is nominated: one mail to the brand inbox with that person in Cc (Marek: "so that it lands in
//      cc"). It is also the notice the law asks for when details come from somebody else (GDPR article 14): who we are, what
//      we hold, from whom, why, how long, their rights. It names the nominator by name and company only, never their email or
//      LinkedIn, and Reply-To is the brand inbox only, so a "no" reaches nobody else.
// A nominee hears from us at most twice in 6 hours; a name or company with a link in it is refused. Nothing personal goes to
// Snap's log. Label "Ambassador nominations"; what nobody answered goes to the bin after 12 months (tidyNominations).
var NOMINATION_LIMITS = { hour: 10, day: 40, perAddress: 5 };
var NOMINEE_LIMITS = { hour: 10, day: 40, perAddress: 2 };
var NOMINATION_LABEL = 'Ambassador nominations';

// The four details of one person, or null when one is missing or wrong. p: '' = the sender, 'their_' = the nominee.
function nominationPerson(q, p) {
  var d = { name: clean(q[p + 'name'], 80), company: clean(q[p + 'company'], 120), email: clean(q[p + 'email'], 254).toLowerCase(), linkedin: clean(q[p + 'linkedin'], 300) };
  if (!d.name || !d.company || /https?:|www\.|\/\//i.test(d.name + ' ' + d.company)) return null;
  if (!/^[^\s@<>,;"]+@[^\s@<>,;"]+\.[^\s@<>,;"]+$/.test(d.email)) return null;
  if (!/^https?:\/\/([a-z0-9-]+\.)*linkedin\.com\/[^\s<>"]+$/i.test(d.linkedin)) return null;
  d.lines = 'Name: ' + d.name + '\nCompany: ' + d.company + '\nEmail: ' + d.email + '\nLinkedIn: ' + d.linkedin;
  return d;
}

function ambassadorNomination(q) {
  var brandKey = String(q.brand || '').toLowerCase();
  var brand = ['llmday', 'sreday', 'platformday'].indexOf(brandKey) !== -1 ? BRANDS[brandKey] : null;
  var other = q.who === 'other', by = nominationPerson(q, ''), who = other ? nominationPerson(q, 'their_') : by;
  if (!brand || !by || !who || q.agree !== true || q.consent !== true || (q.who !== 'self' && !other)) return respond({ ok: false, error: 'invalid fields' });
  if (mailDomain(by.email.split('@').pop()) === 'no' || mailDomain(who.email.split('@').pop()) === 'no') return respond({ ok: false, error: 'email domain' });
  if (other && sendGate('nominee', who.email, NOMINEE_LIMITS, false) !== 'ok') return respond({ ok: false, error: 'busy' });
  if (sendGate('ambassador', by.email, NOMINATION_LIMITS, true) !== 'ok') return respond({ ok: false, error: 'busy' });

  var brandName = AGENT_BRAND_NAMES[brandKey], an = brandKey === 'platformday' ? 'a ' : 'an ';
  var subject = brandName + ' Ambassador Nomination - ' + who.name;   // both mails (Marek, 2026-12-27)
  sendNomination(brand, brandKey, subject,
    (other ? 'Nominated:\n' + who.lines + '\n\nNominated by:\n' + by.lines : by.name + ' would like to be ' + an + brandName + ' ambassador.\n\n' + by.lines) +
    '\n\nThey ticked the box about working on developer communities and agreed to share these details' +
    (other ? ', for the person they nominate too.' : '.') + ' Reply to this mail to answer ' + by.name.split(/\s+/)[0] + '.', { replyTo: by.email });
  if (other) {
    sendNomination(brand, brandKey, subject,
      'Hey ' + who.name.split(/\s+/)[0] + ',\n\n' + by.name + ' from ' + by.company + ' nominated you as ' + an + brandName + ' ambassador.\n\n' +
      'Being an ambassador is not a social media brag badge. It\'s for people who value building developer communities.\n\n' +
      'If that sounds like you, reply to this email and we\'ll take it from there. If not, reply "no" and we\'ll delete your details. We won\'t write about this nomination again unless you reply.\n\n' +
      'Best,\nMark\n\n--\n' +
      'Why you got this: ' + by.name + ' gave SREDAY LIMITED, the company behind ' + brandName + ', your name, company, email and LinkedIn (' + who.linkedin + ') so that we can consider you as an ambassador. ' +
      'We rely on our legitimate interest in finding ambassadors, and delete the nomination after 12 months if nothing comes of it. ' +
      'You can object, or ask to see, correct or delete your details, by replying. More, including how to complain: https://' + brand.site + '/assets/privacy.pdf',
      { replyTo: brand.inbox, cc: who.email });
  }
  tidyNominations();
  return respond({ ok: true });
}

function sendNomination(brand, brandKey, subject, body, options) {
  options.name = SENDER_NAME;
  if (GmailApp.getAliases().indexOf(brand.from) !== -1) options.from = brand.from;
  var message = GmailApp.createDraft(brand.inbox, subject, body, options).send();
  snapLog('lead-form', 'sent', { source: 'lead-form', brand: brandKey, event: AGENT_BRAND_NAMES[brandKey], recipients: options.cc ? 2 : 1,
                                 subject: 'Ambassador nomination', thread: threadOf(message), note: options.cc ? 'to the nominated person' : 'to the inbox' });
  try {
    var thread = message.getThread();
    thread.moveToInbox();
    thread.markUnread();
    thread.markImportant();
    thread.addLabel(GmailApp.getUserLabelByName(NOMINATION_LABEL) || GmailApp.createLabel(NOMINATION_LABEL));
  } catch (err) {
    Logger.log('Sent, but could not file the thread: ' + err);
  }
}

// Once a day at most, when a form comes in: nominations older than 12 months that nobody answered go to Gmail's bin (which
// empties itself after 30 days). A thread with a reply, or with a star, stays.
function tidyNominations() {
  try {
    var props = PropertiesService.getScriptProperties(), day = Utilities.formatDate(new Date(), 'UTC', 'yyyyMMdd');
    if (props.getProperty('nominations_tidied') === day) return;
    props.setProperty('nominations_tidied', day);
    GmailApp.search('label:ambassador-nominations older_than:1y -is:starred', 0, 50).forEach(function (t) {
      // our two mails may share a thread; a reply starts with "Re:", "Odp:", "AW:" and the like
      var answered = t.getMessages().some(function (m) { return /^\s*[^\s:]{1,5}\s*:/.test(m.getSubject()); });
      if (!answered && t.getLastMessageDate().getTime() < Date.now() - 365 * 864e5) t.moveToTrash();
    });
  } catch (err) {
    Logger.log('Could not tidy the nominations: ' + err);
  }
}

function doPost(e) {
  var data;
  try {
    data = JSON.parse(e.postData.contents);
  } catch (err) {
    return respond({ ok: false, error: 'bad json' });
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) return respond({ ok: false, error: 'bad json' });

  // Honeypot filled in -> a bot. Pretend success, send nothing.
  if (data.website) return respond({ ok: true });
  if (data.agent === true) return agentLead(data);
  if (data.kind === 'ambassador') return ambassadorNomination(data);
  tidyNominations();

  var brandKey = String(data.brand || '').toLowerCase();
  if (!BRANDS.hasOwnProperty(brandKey)) brandKey = 'llmday';
  var brand = BRANDS[brandKey];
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
  // The form mails the address it is given: refuse one whose domain cannot receive mail (unknown = let it through)
  if (mailDomain(email.split('@').pop()) === 'no') return respond({ ok: false, error: 'email domain' });
  // Limits: see FORM_LIMITS. A repeat from the same address answers ok and sends nothing more.
  var gate = sendGate('form', email, FORM_LIMITS, true);
  if (gate === 'busy') return respond({ ok: false, error: 'busy' });
  if (gate === 'repeat') return respond({ ok: true });

  var firstName = name.split(/\s+/)[0];
  // 'Sponsoring' / 'Hosting' / 'Sponsoring and potentially also Hosting' (bold words in the HTML version)
  var words = interests.map(function (i) { return INTEREST_WORDS[i]; });
  // 'Sponsoring' / 'Sponsoring and potentially also Hosting' / 'Sponsoring and potentially also Hosting and Partnering'
  var interestPhrase = words[0] + (words.length > 1 ? ' and potentially also ' + joinProse(words.slice(1)) : '');
  var bold = words.map(function (w) { return '<b>' + w + '</b>'; });
  var interestHtml = bold[0] + (bold.length > 1 ? ' and potentially also ' + joinProse(bold.slice(1)) : '');

  // the same title as the meeting in the calendar (badger repo, snoop/book.go)
  var subject = company + ' <> ' + brands.join(', ');
  var meeting = meetingLine(data.meeting, firstName);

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
  var callLine = !meeting ? 'In the meantime, you can schedule a quick call here: ' + calendly
               : meeting.kind === 'booked' ? 'The calendar invite is in your inbox. Talk to you then!'
               : meeting.kind === 'wish' ? 'Mark will confirm the time.'
               : 'Reply with a few times that suit you, and we\'ll set up the call.';
  var outro = '\n\nMark will reply and share the ' + (brandKey === 'conf42' ? 'Conf42 prospectus' : 'relevant prospectuses') + ' soon.' + '\n\n' +
    callLine + '\n\n' +
    'Best,' + '\n' + 'Mark';
  // who holds the details, for what, and how to have them deleted (GDPR, 2026-12-27): also reaches somebody whose address was typed in by another person
  var privacyUrl = brandKey === 'conf42' ? 'https://www.conf42.com/privacy-policy.pdf' : 'https://' + brand.site + '/assets/privacy.pdf';
  var why = 'Why you got this: this address was given in the sponsor form on ' + brand.site + '. SREDAY LIMITED, the company behind ' + AGENT_BRAND_NAMES[brandKey] +
    ', uses your details to reply and tailor the offer. If we have a call, it will be transcribed by AI so we don\'t miss anything important. Not you, or want your details deleted? Just reply. Privacy: ';

  // plain-text version (fallback for clients that do not render HTML)
  var body =
    intro +
    name + ' from ' + company + ' would like to learn more about ' + interestPhrase + ':' + '\n\n' +
    (meeting ? meeting.text + '\n\n' : '') +
    lines.join('\n') +
    outro + '\n\n--\n' + why + privacyUrl;

  // HTML version: same text, interest words in bold
  var htmlBody =
    '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:#111">' +
    nl2br(esc(intro)) +
    '<b>' + esc(name) + '</b> from <b>' + esc(company) + '</b> would like to learn more about ' + interestHtml + ':<br><br>' +
    (meeting ? '<b>' + esc(meeting.text) + '</b><br><br>' : '') +
    lines.map(esc).join('<br>') +
    nl2br(esc(outro)).replace(esc(calendly), '<a href="' + calendly + '">' + calendly + '</a>') +
    '<div style="margin-top:18px;font-size:12px;color:#666">' + esc(why) + '<a href="' + privacyUrl + '" style="color:#666">' + privacyUrl + '</a></div>' +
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
  Logger.log('Lead sent: (%s) -> %s [%s / %s / %s / %s]', company, brand.inbox,   // no name or address in the log
             interests.join('+'), brands.join('+'), regions.join('+'),
             budget + ' from ' + source + (eventLine ? ' / event ' + eventLine : '') + (goal ? ' / goal ' + goal : ''));
  return respond({ ok: true });
}

// ---- helpers -------------------------------------------------------------

// What the form says about a meeting (since 2026-12-26 it books one itself, home/_templates/_meeting.html):
// { none: true } | { start: minutes since 1970, minutes: 15 or 30, booked: true or false } | nothing.
function meetingLine(m, firstName) {
  if (!m || typeof m !== 'object') return null;
  if (m.none === true) return { kind: 'none', text: firstName + ' would like to meet, but no slot was convenient.' };
  var at = Number(m.start) * 60000, now = Date.now();
  if (!(at > now - 864e5 && at < now + 40 * 864e5) || (m.minutes !== 15 && m.minutes !== 30)) return null;
  var when = Utilities.formatDate(new Date(at), 'Europe/London', "EEEE, MMMM d yyyy, h:mm a") + ' UK time, ' + m.minutes + ' minutes.';
  return m.booked === true ? { kind: 'booked', text: firstName + ' booked a meeting: ' + when }
                           : { kind: 'wish', text: firstName + ' asked for a meeting: ' + when + ' It is not in the calendar yet.' };
}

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
