#!/usr/bin/env python3

import json
import datetime
import math
import re
import os
import csv
import html
import textwrap
import string
import yaml
from datetime import timedelta
import markdown

from jinja2 import Environment, FileSystemLoader
from jinja_markdown import MarkdownExtension

# ── "Companies presenting" hygiene ────────────────────────────────────────────
# Speakers who prefer to stay stealth often put a JOB TITLE in the organization
# column ("Principal Software Engineer", "Team Lead, SRE", "ex-Google SRE").
# looks_like_job_title() decides, per "&"-separated part, whether a value is a
# title rather than a company, so it never reaches the About panel or the
# sponsorship stats. Company names that merely contain such words survive
# ("Varnish Software", "Reliability Engineering Lab", "Pawel Bulowski AI Consulting").
import re as _jt_re

_JT_EXPLICIT = {
    'stealth', 'stealth startup', 'stealth mode', 'sre author', 'independent', 'freelance',
    'freelancer', 'self-employed', 'self employed', 'consultant', 'n/a', 'na', 'none', 'tbd', '-',
    'various', 'multiple', 'private', 'personal', 'confidential', 'undisclosed', 'own company',
}
# a value ENDING in one of these words is a role, not a company
_JT_ROLE_NOUNS = {
    'engineer', 'engineers', 'developer', 'developers', 'architect', 'scientist', 'researcher',
    'consultant', 'advisor', 'adviser', 'lead', 'manager', 'director', 'founder', 'co-founder',
    'cofounder', 'cto', 'ceo', 'cio', 'coo', 'cpo', 'ciso', 'vp', 'head', 'sre', 'devops',
    'evangelist', 'advocate', 'specialist', 'analyst', 'author', 'student', 'professor',
    'contractor', 'principal', 'intern', 'owner', 'strategist', 'practitioner', 'expert', 'coach',
    'trainer', 'programmer', 'administrator', 'technologist', 'executive', 'officer', 'president',
    'speaker', 'blogger', 'investor', 'mentor', 'fellow', 'phd', 'entrepreneur', 'designer',
    'writer', 'hacker', 'tester', 'freelancer', 'auditor', 'operator', 'educator', 'instructor',
}
# words that only ever appear in titles, never as the distinctive part of a company name
_JT_VOCAB = {
    'senior', 'sr', 'junior', 'jr', 'staff', 'principal', 'lead', 'chief', 'head', 'of', 'and',
    'the', 'a', 'ai', 'ml', 'mlops', 'devops', 'devsecops', 'sre', 'data', 'cloud', 'platform',
    'software', 'site', 'reliability', 'security', 'full', 'stack', 'fullstack', 'full-stack',
    'backend', 'back-end', 'frontend', 'front-end', 'web', 'mobile', 'systems', 'system',
    'infrastructure', 'infra', 'engineering', 'science', 'product', 'technical', 'tech', 'it',
    'observability', 'kubernetes', 'network', 'solutions', 'team', 'engineer', 'developer',
    'architect', 'scientist', 'researcher', 'consultant', 'advisor', 'manager', 'director',
    'founder', 'analyst', 'specialist', 'evangelist', 'advocate', 'freelance', 'independent',
    'contractor', 'author', 'expert', 'practitioner', 'strategist', 'programmer', 'ex',
} | _JT_ROLE_NOUNS
_JT_SENIORITY = _jt_re.compile(r'\b(senior|sr\.?|junior|jr\.?|staff|principal|chief|head of|vp of|director of|team lead)\b', _jt_re.I)
# generic tech nouns: a short part made only of these next to a title part is a title fragment
_JT_GENERIC = {'cloud', 'software', 'data', 'ai', 'ml', 'platform', 'security', 'systems', 'infrastructure', 'azure', 'aws', 'gcp'}


def _jt_tokens(part):
    return [t for t in _jt_re.split(r"[\s,/|]+", part.lower().strip()) if t]


def _jt_part_is_title(part):
    p = part.strip()
    if not p:
        return True
    low = p.lower()
    if low in _JT_EXPLICIT:
        return True
    toks = _jt_tokens(p)
    if not toks:
        return True
    last = toks[-1].strip('.()')
    if last in _JT_ROLE_NOUNS:
        return True
    if toks[0].startswith('ex-') or ' ex-' in low:
        return True
    if _JT_SENIORITY.search(p) and any(t.strip('.()') in _JT_ROLE_NOUNS for t in toks):
        return True
    if all(t.strip('.()') in _JT_VOCAB for t in toks):
        return True
    return False


def looks_like_job_title(org):
    """True when the whole organization value should be dropped (every part is a title)."""
    return all(_jt_part_is_title(p) for p in org.split('&'))


# Marek 2026-10-17: a super focused list. Legal suffixes go ("Mirror Panel Inc." -> "Mirror Panel"), and so do
# "(ex-Google)" / "formerly Meta" asides and job titles sitting next to the company ("Acme, Independent Researcher").
_JT_LEGAL = _jt_re.compile(
    r'(?:[\s,]+(?:inc|incorporated|llc|l\.l\.c|ltd|limited|gmbh|ag|plc|corp|corporation|co|company|s\.?a|'
    r'b\.?v|n\.?v|s\.?r\.?l|s\.?a\.?s|oy|ab|pty(?:\s+ltd)?|pvt(?:\s+ltd)?|private\s+limited|'
    r'sp\.?\s*z\s*o\.?\s*o|kg|ug|sarl|s\.?p\.?a|lp|llp)\.?)+\s*$', _jt_re.I)
_JT_ASIDE = _jt_re.compile(r'\(\s*(?:ex|former|formerly|previously|prev)\b[^)]*\)', _jt_re.I)


# universities and schools aren't presenting companies either (Marek 2026-10-25), in the common languages:
# university / université / universidad(e) / università / Universität / universiteit / universitet / uniwersytet /
# univerzita / universitatea / üniversitesi / университет / Hochschule / politechnika / egyetem / yliopisto /
# ülikool / sveučilište / πανεπιστήμιο / 大学 / 대학교 / جامعة / אוניברסיטה / มหาวิทยาลัย / विश्वविद्यालय / đại học.
# No word boundary in front: compounds ("Fachhochschule") and scripts without spaces (東京大学) still match
_JT_ACADEMIC = _jt_re.compile(
    r'(?:univ[eе]rsi[tdт]\w*|univerz\w*|uniwersyt\w*|üniversite\w*|universitaet\w*|университет\w*|університет\w*|'
    r'универзитет\w*|hochschule|polytechni\w*|politecnic\w*|politechnik\w*|polytechnique|egyetem\w*|yliopisto\w*|'
    r'ülikool\w*|sveučilišt\w*|sveuciliste|πανεπιστήμ\w*|大学|大學|대학교|جامعة|אוניברסיט|มหาวิทยาลัย|'
    r'विश्वविद्यालय|đại\s+học|'
    r'\bcollege\b|\binstitute\s+of\s+technology|\binstituto\s+tecnol|\bschool\s+of\b|\bbusiness\s+school\b|'
    r'\btu\s+(?:munich|münchen|berlin|delft|dresden|wien|vienna|darmstadt|eindhoven)\b|'
    r'\b(?:lse|mit|ucl|eth\s+zurich|epfl|kth|tum|iit|iisc|kaist|nus|ntu|agh)\b)', _jt_re.I)

_JT_OURS = _jt_re.compile(r'\b(?:sre\s*day|llm\s*day|platform\s*day|conf\s*42|prompt\s+engineering\s+conference|devops\s+not\s+dead)\b', _jt_re.I)


def _org_clean(part):
    """One company part without legal suffixes or stray punctuation."""
    p = _jt_re.sub(r'\s+', ' ', part).strip(' ,;|/-')
    for _ in range(3):
        q = _JT_LEGAL.sub('', p).strip(' ,;|/-')
        if q == p or not q:
            break
        p = q
    return p


def company_parts(org):
    """The parts of an organization value that are real companies (titles, ex-employers and legal suffixes removed)."""
    org = _JT_ASIDE.sub(' ', str(org or ''))
    # "&" splits only with spaces around it, so "AT&T" stays whole
    parts = [_org_clean(p) for p in _jt_re.split(r'\s+&\s+|\s*[;|,]\s*|\s+/\s+', org.strip())]
    parts = [p for p in parts if p and not _JT_LEGAL.fullmatch(' ' + p)
             and not _jt_re.match(r'(?:ex|former|formerly|previously)\b', p, _jt_re.I)]
    if not parts:
        return []
    flags = [_jt_part_is_title(p) for p in parts]
    if any(flags):
        # sibling rule: "Azure Cloud & AI Architect and Advisor" -> "Azure Cloud" is a title fragment
        for i, p in enumerate(parts):
            toks = _jt_tokens(p)
            if not flags[i] and 0 < len(toks) <= 2 and all(t in _JT_GENERIC for t in toks):
                flags[i] = True
    # our own brands aren't presenting companies (Marek 2026-10-19: "SREday Team" in the list); Reliaburger stays
    keep = []
    for p, f in zip(parts, flags):
        if not p or f or _JT_OURS.search(p):
            continue
        if _JT_ACADEMIC.search(p):
            # "T-Labs and Kozminski University": keep the company, drop the university
            keep += [q.strip() for q in _jt_re.split(r'\s+and\s+', p) if q.strip() and not _JT_ACADEMIC.search(q)]
        else:
            keep.append(p)
    return keep
# ─────────────────────────────────────────────────────────────────────────────

DIVIDER = "#"*80
DEFAULT_TALK_DURATION = 30
SITEMAP_URLS = []

def generate_short_url(url):
    url = url.replace(" ", "-").replace("_", "-")
    url = ''.join(filter(lambda x: x in string.printable, url))
    url = re.sub('[^a-zA-Z0-9]', '-', url)
    url = re.sub('[-]+', '-', url)
    return url[:100]

def generate_talk_url(talk):
    url = "{name1}{name2}{company}{title}".format(
        name1=talk.get("name", "").replace(" ", "_"),
        name2=("_" + talk.get("co-speaker", "").replace(" ", "_")) if talk.get("co-speaker") else "",
        company=("_" + talk.get("organization", "").replace(" ", "_")) if talk.get("organization") else "",
        title=("_" + talk.get("title", "").replace(",", "_").replace(" ", "_")) if talk.get("title") else "",
    )
    url = ''.join(filter(lambda x: x in string.printable, url))
    url = re.sub('[\\W]+', '', url)
    return url[:100]

# talks.csv "status" column (Marek 2026-10-03). New values: talk / keynote / workshop / draft.
# Legacy values keep working: "confirmed" (anything containing it) = talk, anything containing
# "keynote" = keynote. draft = waiting for the speaker's confirmation: left out of the build, counted
# on /status/. Anything else (declined, ...) stays hidden. Same rules in home/_build/generate.py
# and _build/redflag.py.
LIVE_KINDS = ('talk', 'keynote', 'workshop')

def talk_kind(status):
    s = str(status or '').strip().lower()
    if re.search(r'\bdraft\b', s):
        return 'draft'
    if re.search(r'unconfirm|\bnot\s+(yet\s+)?(confirm|accept|select|attend|coming|speaking|sure)|(?<!not )(declin|reject|cancel|withdr)|no[\s_-]*show', s):
        return None                          # turned down or not sure yet, whatever else the cell says ("keynote - cancelled")
    if 'keynote' in s:
        return 'keynote'
    if re.search(r'\bworkshop\b', s):
        return 'workshop'
    if 'confirmed' in s or re.search(r'\btalk\b', s):
        return 'talk'
    return None

def is_talk(row):
    """A row of talks.csv that is somebody's talk on the site. An agenda row ("_Coffee Break_") and a name still to be
    found (empty, TBA) stay in the schedule, but they are no talk: not counted towards the lineup, no page of their own."""
    name = str(row.get('name') or '').strip()
    return talk_kind(row.get('status')) in LIVE_KINDS and bool(name) and not name.startswith('_') \
        and not re.fullmatch(r'\W*(tb[acd]|to be (announced|confirmed))\W*', name, re.I)

_KEYNOTE_PREFIX = re.compile(r'^\s*keynote\s*:\s*', re.I)
_WORKSHOP_PREFIX = re.compile(r'^\s*(?:\d+\s*h\s+)?workshop\s*:\s*', re.I)

def talk_pill(talk):
    """(pill, title without the prefix the pill replaces). Keynote: status keynote, or the legacy
    "Keynote:" title prefix (also on a confirmed row). Workshop: status workshop."""
    title = (talk.get("title") or "").strip()
    kind = talk.get("kind")
    if kind == 'keynote' or _KEYNOTE_PREFIX.match(title):
        return 'Keynote', _KEYNOTE_PREFIX.sub('', title)
    if kind == 'workshop':
        return 'Workshop', _WORKSHOP_PREFIX.sub('', title)
    return '', title

def md_plain(text):
    """Markdown -> plain text for places that show the abstract as text (schedule preview, short abstracts):
    "[SREday](https://sreday.com/)" -> "SREday", **bold** / _italic_ / `code` / "## heading" / "- item" lose
    their markup, raw <tags> go; the full description (talk page, modal) still renders the markdown"""
    if not text:
        return ''
    html_out = markdown.markdown(str(text))
    out = re.sub(r'</?(?:p|li|ul|ol|h[1-6]|br|div|blockquote|pre|hr|tr|table)\b[^>]*>', ' ', html_out)   # blocks -> a space
    out = re.sub(r'<[^>]+>', '', out)                                                                    # inline tags go
    out = html.unescape(out)
    out = re.sub(r'\*+', '', out)                    # leftover * / ** (unclosed or mismatched emphasis)
    out = re.sub(r'(?<!\w)_+|_+(?!\w)', '', out)     # leftover _ / __ at word edges; snake_case keeps its underscores
    return re.sub(r'\s+', ' ', out).strip()

# Nobody gets doxxed on our sites, not even by themselves (Marek 2026-11-18): an email address or a +country phone
# number in any talks.csv cell (typed into the LinkedIn field, "contact me at ..." in a bio) never reaches a page.
_DOX = re.compile(r"(?:mailto:)?[\w.+'-]+@[\w-]+(?:\.[\w-]+)+|(?<![\w/=.#-])\+\d[\d ()./-]{7,}\d")

def undox(v):
    return _DOX.sub("", v) if isinstance(v, str) else v

def read_csv(path):
    """ Read the pre-process the CSV """
    items = []
    with open(path, 'r', encoding='utf-8') as f:
        # strip NUL bytes that some editors (e.g. Excel UTF-16 export) leave in
        reader = csv.DictReader(line.replace('\0', '') for line in f)
        for item in reader:
            item = {k: undox(v) for k, v in dict(item).items()}
            if "abstract" in item:
                item["abstract_s"] = textwrap.shorten(md_plain(item.get("abstract","")), 300, placeholder="...")
                item["abstract_m"] = textwrap.shorten(md_plain(item.get("abstract","")), 1000, placeholder="...")
            items.append(item)
    return items


# Jinja init
file_loader = FileSystemLoader("_templates")
env = Environment(loader=file_loader)
env.add_extension(MarkdownExtension)
env.filters["short_url"] = generate_short_url
_MD_INLINE_BULLET = re.compile(r'\s+\*\s+(?=[A-Z0-9"“(])')
_MD_LIST_ITEM = re.compile(r'^(?:[*+-]|\d+[.)])\s+\S')
# "[site.io](site.io)" in a bio (no https://) would link to /<event>/site.io and 404 on our own site
_MD_BARE_HREF = re.compile(r'href="(?![a-zA-Z][a-zA-Z0-9+.-]*:|[/#.?])([^"\s/]+\.[a-zA-Z]{2,}(?:[/?#][^"]*)?)"')
def _md_fix_bare_links(html):
    return _MD_BARE_HREF.sub(r'href="https://\1"', html)
def _markdown_no_headers(text):
    lines = []
    for line in text.split('\n'):
        # bullets pasted on one line ("explores: * Why X * The Y * Z"): 2+ " * Capitalised" -> one item per line
        if line.count('**') % 2:                  # an unpaired ** would print literally: drop the last one
            _k = line.rfind('**')
            line = line[:_k] + line[_k + 2:]
        if len(_MD_INLINE_BULLET.findall(line)) >= 2:
            lines.extend(_MD_INLINE_BULLET.sub('\n* ', line).split('\n'))
        else:
            lines.append(line)
    cleaned = []
    for line in lines:
        stripped = line.lstrip()
        # a list straight under a paragraph ("covering:\n* item") needs a blank line first, or markdown
        # prints the "* " literally
        if _MD_LIST_ITEM.match(stripped) and cleaned and cleaned[-1].strip() and not _MD_LIST_ITEM.match(cleaned[-1].lstrip()):
            cleaned.append('')
        if stripped.startswith('#'):
            # convert "#### Heading" → "**Heading**"
            heading_text = stripped.lstrip('#').strip()
            cleaned.append('**%s**' % heading_text)
        else:
            cleaned.append(line)
    return _md_fix_bare_links(markdown.markdown('\n'.join(cleaned)))
env.filters["markdown"] = _markdown_no_headers
env.filters["plain"] = md_plain
def dedupe(items):
     present = set()
     output = []
     for item in items:
         name = item.get("name")
         if name not in present:
             output.append(item)
             present.add(name)
     return output
env.filters["dedupe"] = dedupe
# THE MENU FOLLOWS THE PAGE (Marek 2026-12-23): the ids of the sections a finished page really has. _templates/_base.html
# writes the menu from this list, so an item cannot point at a section that is not there. Left out: what is commented out,
# and a section marked data-soon (it only says "coming soon").
def sections(page_html):
    page_html = re.sub(r"<!--.*?-->", "", str(page_html), flags=re.S)
    return [m.group(1) for m in re.finditer(r"<(?:section|div)\b(?![^>]*\sdata-soon\b)[^>]*?\sid=\"([^\"]+)\"", page_html)]
env.filters["sections"] = sections
# Sponsor logos are square files with their empty space baked in. On phones the grid pulls each logo's own empty
# top/bottom margin in (theme.css, --trim), so the rows sit closer; the files are never touched and nothing is cropped.
_LOGO_TRIM = {}
def logo_trim(logo):
    if logo not in _LOGO_TRIM:
        try:
            from PIL import Image as _LtImage, ImageChops as _LtChops
            _im = _LtImage.open("../sponsors/" + logo).convert("RGBA")
            _ink = _LtChops.multiply(_im.getchannel("A"), _im.convert("L").point(lambda v: 0 if v > 245 else 255))   # near-white counts as empty
            _box = _ink.point(lambda v: 255 if v > 20 else 0).getbbox()
            _w, _h = _im.size
            _free = min(_box[1], _h - _box[3]) / _w if _box else 0   # CSS % margins are relative to the width
            _LOGO_TRIM[logo] = max(0, int(_free * 100) - 3)           # keep a little air
        except Exception:
            _LOGO_TRIM[logo] = 0
    return _LOGO_TRIM[logo]
env.filters["logo_trim"] = logo_trim

# load the context from the metadata file
print(DIVIDER)
print("Loading context")
talks_raw = read_csv("./_db/talks.csv")
with open('metadata.yml', encoding='utf-8') as f:
    context = yaml.load(f, Loader=yaml.FullLoader)
    BASE_FOLDER = "./" + context.get("base_folder")



def _luma_keep(j):
    """AEO (2026-12-12): the Luma answer the build already fetches also carries the ticket names and prices and the
    venue's address. Kept for the ticket line above the Luma frame (tickets.html) and the event's JSON-LD: tickets on
    sale now or later (not hidden, not disabled, not past their last day), the Luma page, the full address."""
    ev = j.get("event") or {}
    geo = ev.get("geo_address_info") or {}
    context["luma_place"] = {"url": ("https://luma.com/" + ev["url"]) if ev.get("url") else "",
                             "full_address": str(geo.get("full_address") or ""), "city": str(geo.get("city") or ""),
                             "country": str(geo.get("country") or ""), "end_at": str(ev.get("end_at") or "")}
    _now = datetime.datetime.now(datetime.timezone.utc)
    _sym = {"GBP": "\u00a3", "USD": "$", "EUR": "\u20ac"}
    def _when(v):
        try:
            return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")) if v else None
        except ValueError:
            return None
    _out = []
    for t in j.get("ticket_types") or []:
        if t.get("is_hidden") or t.get("is_disabled") or not str(t.get("name") or "").strip():
            continue
        _end, _start = _when(t.get("valid_end_at")), _when(t.get("valid_start_at"))
        if _end and _end < _now:
            continue
        _cents = t.get("cents")
        if _cents is None and t.get("type") != "free":
            continue
        _cents, _cur = int(_cents or 0), str(t.get("currency") or "").upper()
        _amt = ("%d" % (_cents // 100) if _cents % 100 == 0 else "%.2f" % (_cents / 100.0))
        _amt = "{:,}".format(int(_amt)) if _amt.isdigit() else _amt
        _price = "Free" if _cents == 0 else (_sym[_cur] + _amt if _cur in _sym else "%s %s" % (_amt, _cur))
        _note = ""
        try:                                       # dates in the event's own timezone (an early bird ends at 23:59 local)
            _tz = datetime.datetime.fromisoformat(str(context.get("start_time") or "")).tzinfo
        except ValueError:
            _tz = None
        if _start and _start > _now:
            _note = "from %s" % (_start.astimezone(_tz) if _tz else _start).strftime("%B %-d, %Y")
        elif _end:
            _note = "until %s" % (_end.astimezone(_tz) if _tz else _end).strftime("%B %-d, %Y")
        _out.append({"name": str(t["name"]).strip(), "cents": _cents, "currency": _cur, "price": _price, "note": _note,
                     "valid_from": str(t.get("valid_start_at") or ""), "valid_through": str(t.get("valid_end_at") or "")})
    context["luma_offers"] = _out


def luma_is_free(evt_id):
    """Luma's own answer, free or paid - only an EXPLICIT one counts (Marek 2026-10-09: the CI build got a page without
    "is_free" from Luma, read it as paid and put PLAT60 on free PLATFORMday Austin). The JSON event API first, then the
    embed page; no clear answer = luma_connected stays off, so the teasers show no code ball at all rather than a wrong one."""
    if not evt_id:
        return False
    import urllib.request
    for url in ("https://api.lu.ma/event/get?event_api_id=%s" % evt_id, "https://luma.com/embed/event/%s/simple" % evt_id):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "accept": "application/json, text/html"})
            body = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "ignore")
        except Exception as e:
            print("WARN: Luma pricing not readable at %s (%s)" % (url.split('?')[0], e))
            continue
        _m = re.search(r'"is_free"\s*:\s*(true|false)', body)
        try:                                       # ticket types on sale: the embed grows by one row each (luma_fit in tickets.html)
            _lj = json.loads(body)
            context["luma_tickets"] = len([t for t in _lj.get("ticket_types") or []
                                           if not t.get("is_hidden") and not t.get("is_disabled")])
            _luma_keep(_lj)
        except Exception:                          # noqa: BLE001 - the embed page, not the JSON API: no count, default heights
            pass
        if _m:
            context["luma_connected"] = True   # Luma answered: only then may a teaser show a code ball (Marek 2026-10-08)
            return _m.group(1) == "true"
        print("WARN: Luma answered %s without is_free (%d bytes: %r)" % (url.split('?')[0], len(body), body[:120]))
    print("WARN: free or paid unknown for %s - teasers show no code ball" % evt_id)
    return False


context["luma_is_free"] = luma_is_free(context.get("luma_evt"))
if context.get("registration_free") is not None:   # events not on Luma (e.g. in10t_event): metadata says free or not
    context["luma_is_free"] = bool(context.get("registration_free"))
print("Luma event %s is_free=%s" % (context.get("luma_evt") or "(none)", context["luma_is_free"]))

# ── CFP status from cfp.ninja (build time) ───────────────────────────────────
# The hero pill reads "CFP" while the event's cfp.ninja CFP is open and "Register" (-> #tickets) once it is
# closed. cfp.ninja's own rule: open only if cfp_status == "open" AND now < cfp_close_at; closed/reviewing/
# complete -> closed. Anything uncertain (no cfp.ninja URL, network error, 404, not yet open) keeps "CFP".
# SKIP_CFP_CHECK=1 skips the request (offline builds). Past events are never probed (the pill is not shown).
def cfp_ninja_slug(url):
    m = re.match(r'^https?://(www[.])?cfp[.]ninja/e/([^/?#]+)', str(url or '').strip())
    return m.group(2) if m else None


def cfp_is_open(url, event_state):
    slug = cfp_ninja_slug(url)
    if not slug or event_state == 'after':
        return True
    if os.environ.get('SKIP_CFP_CHECK'):
        print("CFP %s: check skipped (SKIP_CFP_CHECK), keeping the CFP pill" % slug)
        return True
    try:
        import json as _json
        import urllib.request
        req = urllib.request.Request("https://cfp.ninja/api/v0/e/%s" % slug, headers={"User-Agent": "Mozilla/5.0"})
        data = _json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "ignore"))
        ev = data.get('data', data) if isinstance(data, dict) else {}
        status = str(ev.get('cfp_status') or '').lower()
        close_at = str(ev.get('cfp_close_at') or '')
        context['cfp_close_at'] = close_at                 # the dated call-for-papers line on the event page (AEO, 2026-12-12)
        context['cfp_known'] = True
        closed = status in ('closed', 'reviewing', 'complete')
        if status == 'open' and close_at:
            try:
                close_dt = datetime.datetime.fromisoformat(close_at.replace('Z', '+00:00'))
                if close_dt.tzinfo is None:
                    close_dt = close_dt.replace(tzinfo=datetime.timezone.utc)
                closed = datetime.datetime.now(datetime.timezone.utc) >= close_dt
            except ValueError:
                pass
        print("CFP %s: %s (status=%s, closes %s)" % (slug, 'closed' if closed else 'open', status or '?', close_at or '?'))
        return not closed
    except Exception as e:
        print("WARN: could not check cfp.ninja status for %s (%s); keeping the CFP pill" % (slug, e))
        context['cfp_known'] = getattr(e, 'code', None) != 404   # cfp.ninja does not know it yet: no call-for-papers line
        return True


context["cfp_open"] = cfp_is_open(context.get("cfp_url"), context.get("event_state"))

# HEADER "ON STAGE" (stage_city in metadata.yml): the city's six things turn in 3D where it has their models (home/assets/stage/city/<city>/<city>.bin).
# With the six pictures alone they stay flat and float, like on every phone (2026-12-24, the past events' cities)
context['stage_3d'] = bool(context.get('stage_city')) and os.path.exists(os.path.join('..', 'home', 'assets', 'stage', 'city', str(context.get('stage_city')), '%s.bin' % context.get('stage_city')))

# og:image / twitter:image — use this event's card image from home/metadata.yml
# (the single source of truth for the events list), falling back to the first
# hero picture when the event has no card yet
import os as _os
_og_photo = None
_og_home_meta = {}
_og_home_meta_path = '../home/metadata.yml'
if _os.path.exists(_og_home_meta_path):
    with open(_og_home_meta_path, encoding='utf-8') as _f:
        _og_home_meta = yaml.load(_f, Loader=yaml.FullLoader)
    # sponsor lead form endpoint: home/metadata.yml is the single source of truth (backend: _build/lead-form.gs)
    context.setdefault('lead_form_url', (_og_home_meta or {}).get('lead_form_url', ''))
    # speaker onboarding endpoint (hidden /onboarding/ page; backend: _build/onboarding-form.gs in llmday)
    context.setdefault('onboarding_form_url', (_og_home_meta or {}).get('onboarding_form_url', ''))
    # speaker fast-track endpoint (hidden /fasttrack/ page; backend: _build/fasttrack-form.gs in llmday)
    context.setdefault('fasttrack_form_url', (_og_home_meta or {}).get('fasttrack_form_url', ''))
    # speaker waitlist endpoint (hidden /waitlist/ page; backend: _build/waitlist-form.gs in llmday)
    context.setdefault('waitlist_form_url', (_og_home_meta or {}).get('waitlist_form_url', ''))
    # community hero endpoint (hidden /communityhero/ page; backend: _build/communityhero-form.gs in llmday)
    context.setdefault('communityhero_form_url', (_og_home_meta or {}).get('communityhero_form_url', ''))
    # speaker invitation letter endpoint (hidden /invitation/ page; backend: _build/invitation-form.gs in llmday)
    context.setdefault('invitation_form_url', (_og_home_meta or {}).get('invitation_form_url', ''))
    # sponsor onboarding endpoint (hidden /onboardsponsor/ page; backend: _build/sponsor-onboarding-form.gs in llmday)
    context.setdefault('sponsor_onboarding_form_url', (_og_home_meta or {}).get('sponsor_onboarding_form_url', ''))
    _og_current_folder = _os.path.basename(_os.getcwd())
    for _he in (_og_home_meta.get('events') or []) + (_og_home_meta.get('events_past') or []):
        if _he.get('url', '').strip('./').rstrip('/') == _og_current_folder and _he.get('photo_url'):
            _og_candidate = _he['photo_url'].lstrip('./')
            if _os.path.exists(_os.path.join('..', 'home', _og_candidate)):
                _og_photo = _og_candidate
            else:
                print("WARNING: event thumbnail %s not uploaded yet" % _og_candidate)
            break
    # THUMBNAIL "ON STAGE" (Marek 2026-12-23: "keep the current thumbnails made every time we launch a new conference, and saved in /teasers", "the whatsapp/slack/etc. preview will feature the
    # newly done ones"): the link preview of all the event's pages and a download on /<event>/teasers/. The home page keeps its own card (photo_url). Events from 2027 on;
    # _assets/stage-cards/make_cards.py makes it, before every build for an event that has none.
    _th_stage = 'assets/stage/cards/%s-%s.jpg' % (str(_og_home_meta.get('brand_name') or '').lower(), _og_current_folder)
    if _os.path.exists(_os.path.join('..', 'home', _th_stage)):
        _og_photo = _th_stage
        context['event_thumb'] = '%s-%s-thumbnail.jpg' % (str(_og_home_meta.get('brand_name') or '').lower(), _og_current_folder)   # its name in teasers/
        if _os.path.exists(_os.path.join('..', 'home', _th_stage[:-4] + '-square.jpg')):
            context['event_square'] = context['event_thumb'].replace('-thumbnail', '-square')
    elif re.match(r'20(2[7-9]|[3-9]\d)-', _og_current_folder):
        print("WARN: no thumbnail on stage (home/%s): run python _assets/stage-cards/make_cards.py --missing" % _th_stage)
if _og_photo:
    context['og_image_url'] = 'https://%s/%s' % (context['brand_domain'], _og_photo)
elif context.get('hero_pictures'):
    print("WARNING: no event thumbnail available -- og:image falls back to default hero photo")
    context['og_image_url'] = 'https://%s/photos/%s' % (context['brand_domain'], context['hero_pictures'][0].split('/')[-1])
else:
    print("WARNING: no event thumbnail available -- og:image falls back to hero-1.jpg")
    context['og_image_url'] = context.get('base_path', '') + '/assets/images/hero-1.jpg'
print("og:image = %s" % context['og_image_url'])

# ── SPEAKER ONBOARDING: facts for the hidden /onboarding/ page ──────────────
# The page (onboarding.html) posts this dict to the Apps Script, which fills ONE
# universal "Info for speakers" email with it. Optional per-event overrides live
# under `onboarding:` in metadata.yml (event_name, venue_name, venue_address,
# slot_minutes, dinner, extra). Venue name/address are scraped from venue.html.
context.setdefault('onboarding_form_url', '')
_ob_slug = _os.path.basename(_os.getcwd())


def _ob_slug_parts(slug):
    """'2026-san-francisco-q4' -> ('2026', 'San Francisco', 'Q4'); missing parts come back as ''."""
    m = re.match(r'^(\d{4})-(.+?)(?:-q([1-4]))?$', slug)
    if not m:
        return '', '', ''
    return m.group(1), m.group(2).replace('-', ' ').title(), ('Q' + m.group(3)) if m.group(3) else ''


def _ob_event_name(slug, city_name, brand_name):
    """'2026-san-francisco-q4' -> 'SREday San Francisco 2026 Q4' (city from metadata when present)."""
    year, slug_city, quarter = _ob_slug_parts(slug)
    return ' '.join(p for p in [brand_name, city_name or slug_city, year, quarter] if p)


def _ob_venue(path='_templates/venue.html'):
    """(venue_name, venue_address) from the hardcoded venue partial; ('', '') when absent.
    Name = first <h4>; address = the <p> right after it, <br>-separated lines joined with ', ',
    stopping at the first blank line (London-q3 lists 'Tube access' after a blank <br />)."""
    try:
        with open(path, encoding='utf-8') as _f:
            html = _f.read()
    except OSError:
        return '', ''
    h4 = re.search(r'<h4[^>]*>(.*?)</h4>', html, re.S | re.I)
    if not h4:
        return '', ''
    name = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h4.group(1))).strip()
    p = re.search(r'</h4>\s*<p[^>]*>(.*?)</p>', html, re.S | re.I)
    if not p:
        return name, ''
    lines = []
    for seg in re.split(r'<br\s*/?>', p.group(1), flags=re.I):
        seg = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', seg)).strip(' ,;')
        if not seg:
            if lines:
                break
            continue
        lines.append(seg)
    return name, ', '.join(lines)


_ob = dict(context.get('onboarding') or {})
# venue_tbc: true in metadata.yml (the venue changed, the new one isn't confirmed): the venue section says "To be
# confirmed soon" with the city only (no address, map or photos), and every page/card names the venue the same way
_VENUE_TBC = 'Venue to be confirmed soon'
if context.get('venue_tbc'):                                 # location_string names the old venue: the city and country stay
    _tbc_loc = [p.strip() for p in str(context.get('location_string') or '').split(',') if p.strip()]
    context['location_string'] = ', '.join(p for p in [str(context.get('city_name') or '').strip() or ''.join(_tbc_loc[-2:-1])]
                                           + _tbc_loc[1:][-1:] if p)
_ob_vname, _ob_vaddr = (_VENUE_TBC, str(context.get('location_string', ''))) if context.get('venue_tbc') else _ob_venue()

# EVENT OVER -> "after" (Marek 2026-10-15): over = metadata says event_state: after, OR a full 24 h have passed since
# the event ended (end of its last day, `days` long, in the event's own timezone). The rule is in _build/event_time.py, one
# for every page and robot. The build then treats the event as event_state "after" whatever metadata.yml says (in memory
# only, the yml is never written here); the daily scheduled build picks that moment up. Decided before anything else, so a
# finished event is never auto-published.
import sys as _et_sys
_et_sys.path.insert(0, os.path.join('..' if os.path.isdir('../_build') else '../..', '_build'))
import event_time as _event_time


def _event_over(meta=None):
    """This event, or the one whose metadata is passed in."""
    return _event_time.over(context if meta is None else meta)


if _event_over() and str(context.get('event_state') or '').strip() != 'after':
    print("Event over (24 h past its last day): event_state %s -> after" % context.get('event_state'))
    context['event_state'] = 'after'
context['event_ends'] = _event_time.ends(context)            # _base.html: the ticket buttons go at this moment

# AUTO-PUBLISH THE SCHEDULE (Marek 2026-10-06): an event on event_state "before" goes "active" once 70% of its talk
# slots are announced, by the /status/ criteria: live talks.csv rows (talk / keynote / workshop, never draft) against
# 12 slots per track (metadata "tracks"). Only with a confirmed venue ("don't publish schedule if there's no venue"):
# no venue_tbc and a venue name in _templates/venue.html. An event set to active (or after) by hand is left alone.
# Same numbers as _SLOTS_PER_TRACK / SCHEDULE_AUTO_PCT in home/_build/generate.py.
SCHEDULE_AUTO_PCT = 70
SLOTS_PER_TRACK = 12
# 2-day events (Marek 2026-10-20, Campinas 2026): 12 slots per track PER DAY, so the slot counts below use tracks x days
SLOT_DAYS = int(re.sub(r"[^\d]", "", str(context.get("days") or "1")) or 1)
# TRACK OFFSET (Marek 2026-11-08): metadata `track_offset: {<track>: x}` starts that track x slots (DEFAULT_TALK_DURATION
# each) after the others would start it, right after the opening break(s), so a short track needs no filler rows in
# the sheet; the breaks still land where they do on every other track. A negative x digs into the opening break(s)
# instead: the track starts x slots earlier and its first block of talks gets x more rows. Keys are the CSV "track"
# values (on a split 2-day track the offset applies to each day). The offset slots leave (or add to) the slot count.
_track_offset = {str(k).strip(): int(v or 0) for k, v in (context.get("track_offset") or {}).items()}
_toff = lambda track: _track_offset.get(str(track).split(" (day ")[0].strip(), 0)
_TOFF_SLOTS = sum(_track_offset.values())
if str(context.get("event_state") or "").strip() == "before":
    _auto_tracks = int(re.sub(r"[^\d]", "", str(context.get("tracks") or "1")) or 1) * SLOT_DAYS
    _auto_live = sum(1 for t in talks_raw if is_talk(t))
    _auto_pct = round(100.0 * _auto_live / max(_auto_tracks * SLOTS_PER_TRACK - _TOFF_SLOTS, 1))
    _auto_venue = not context.get("venue_tbc") and bool(_ob_vname) \
        and not re.search(r"\b(tba|tbc|tbd|to be (confirmed|announced))\b", _ob_vname, re.I)
    if _auto_pct >= SCHEDULE_AUTO_PCT and _auto_venue:
        context["event_state"] = "active"
        # ...and metadata.yml says so too (Marek 2026-11-05): only the event_state value changes, comments stay;
        # the CI build commits it back to main, so the flip happens once and the file matches the site
        with open('metadata.yml', encoding='utf-8') as f:
            _auto_src = f.read()
        _auto_new = re.sub(r'^(event_state:[ \t]*)["\']?before["\']?', r'\1active', _auto_src, count=1, flags=re.M)
        if _auto_new != _auto_src:
            with open('metadata.yml', 'w', encoding='utf-8') as f:
                f.write(_auto_new)
        print("Schedule auto-published: %d/%d talks (%d%%), event_state before -> active" % (_auto_live, _auto_tracks * SLOTS_PER_TRACK - _TOFF_SLOTS, _auto_pct))
    else:
        print("Schedule not published yet: %d/%d talks (%d%%, publishes at %d%%)%s" % (_auto_live, _auto_tracks * SLOTS_PER_TRACK - _TOFF_SLOTS, _auto_pct, SCHEDULE_AUTO_PCT, "" if _auto_venue else ", and no confirmed venue"))

# SCHEDULE HEADING (Marek 2026-10-17): "Schedule - work in progress" until 80% of the talk slots are filled - the same
# count as above, live talks.csv rows against 12 slots per track - then just "Schedule". An event that is over always
# says "Schedule": a finished event's schedule is what happened.
SCHEDULE_FULL_PCT = 80
_sh_tracks = int(re.sub(r"[^\d]", "", str(context.get("tracks") or "1")) or 1) * SLOT_DAYS
_sh_live = sum(1 for t in talks_raw if is_talk(t))
context["schedule_fill_pct"] = round(100.0 * _sh_live / max(_sh_tracks * SLOTS_PER_TRACK - _TOFF_SLOTS, 1))
context["schedule_wip"] = context["schedule_fill_pct"] < SCHEDULE_FULL_PCT and not _event_over()
print("Schedule heading: %d/%d talks (%d%%)%s" % (_sh_live, _sh_tracks * SLOTS_PER_TRACK - _TOFF_SLOTS, context["schedule_fill_pct"],
                                                  " - work in progress" if context["schedule_wip"] else ""))

# ACTIVE WITHOUT A TALK (Marek 2026-12-23: nothing in the menu that leads to nothing): event_state active set by hand while
# no talk is on the site yet, or after the last one was taken off: built as "before" (Schedule - coming soon), in memory only.
if str(context.get("event_state") or "").strip() == "active" and not _sh_live and not context.get("schedule_embed"):
    print("No talk on the site yet: event_state active is built as before")
    context["event_state"] = "before"
context["has_talks"] = bool(_sh_live)

# FINAL STATS (Marek 2026-10-15): a past event shows its real numbers instead of the metadata estimates ("10+"
# speakers, "100+" attendees). Speakers = the people on the talks.csv lineup (live rows; co-presented sessions and
# panels split into their members, somebody with two talks counted once), exact. Attendees = Luma "Going" (approved
# guests, not check-ins), rounded half up to the nearest 10 (174 -> 170, 175 -> 180; not round(), which takes 165 to
# 160), and never below 50: under that the page says "50". attendees_final in metadata.yml wins over Luma (events on
# someone else's Luma or on in10t). Unknown (no key, Luma down, 0 going: Marek 2026-10-16) = the estimate, as is. Before / active
# events keep the estimates. The Luma count is cached in ../.cache/luma-stats/ (kept by actions/cache): a finished
# event is asked once, never again.
_STATS_CACHE = os.path.join('..', '.cache', 'luma-stats')


def _stats_cache_path(folder, evt):
    return os.path.join(_STATS_CACHE, '%s-%s.json' % (folder, evt))


def _luma_going(evt):
    """Luma's own approved ("Going") count for the event, or None. One /v1/events/get per key until one manages it."""
    import json, urllib.request as _ur, urllib.parse as _up, urllib.error as _ue, time as _time
    base = os.environ.get('LUMA_API_BASE') or 'https://public-api.luma.com'
    keys = [k.strip() for k in os.environ.get('LUMA_API_KEYS', '').split(',') if k.strip()]
    if not keys:
        print("Final stats: no LUMA_API_KEYS, attendees stay the estimate")
        return None
    url = base + '/v1/events/get?' + _up.urlencode({'event_id': evt})
    for key in keys:
        for attempt in (1, 2):
            # Luma's edge blocks Python's default User-Agent: identify as a browser (as home's _luma_get)
            req = _ur.Request(url, headers={'x-luma-api-key': key, 'accept': 'application/json',
                                            'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36'})
            try:
                with _ur.urlopen(req, timeout=20) as resp:
                    ev = json.loads(resp.read().decode('utf-8'))
            except _ue.HTTPError as e:
                if e.code == 429 and attempt == 1:
                    wait = e.headers.get('Retry-After') or ''
                    _time.sleep(min(60, int(wait)) if wait.isdigit() else 10)
                    continue
                print("Final stats: Luma HTTP %d for %s" % (e.code, evt))
                break
            except Exception as e:                     # DNS, timeout, bad JSON: reason only, never the URL/key
                print("Final stats: Luma unreachable for %s (%s)" % (evt, type(e).__name__))
                break
            if (ev or {}).get('access') != 'manage':
                break                                  # next key
            try:
                return int((((ev.get('guest_counts') or {}).get('approved') or {}).get('guests')) or 0)
            except (TypeError, ValueError):
                return None
    print("Final stats: no key manages %s, attendees stay the estimate" % evt)
    return None


def _final_attendees(folder, meta, fetch):
    """Raw final attendee count of an event folder (metadata attendees_final, else cached / fetched Luma Going), or
    None. fetch=False only reads the cache (the timeline, about other events)."""
    import json
    manual = re.sub(r'[^\d]', '', str(meta.get('attendees_final') or ''))
    if manual:
        return int(manual)
    evt = str(meta.get('luma_evt') or '').strip()
    if not evt.startswith('evt-') or 'PLACEHOLDER' in evt or meta.get('luma_no_api') or meta.get('in10t_event'):
        return None
    path = _stats_cache_path(folder, evt)
    try:
        with open(path, encoding='utf-8') as f:
            return int(json.load(f)['going'])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if not fetch:
        return None
    going = _luma_going(evt)
    if going:                                          # never cache a 0 / failure: the next build asks again
        try:
            os.makedirs(_STATS_CACHE, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'going': going, 'fetched': datetime.datetime.now(datetime.timezone.utc).isoformat()}, f)
        except OSError:
            pass
    return going


def _attendees_shown(n):
    """174 -> '170', 175 -> '180'; under 50 -> '50'; None / 0 = unknown -> None (the estimate)."""
    if not n:
        return None
    r = (int(n) + 5) // 10 * 10
    return str(max(r, 50))


context['stats_final'] = False
if context['event_state'] == 'after':
    _fs_names = set()
    for _fs_t in talks_raw:
        _fs_n = str(_fs_t.get('name') or '').strip()
        if not _fs_n or _fs_n.startswith('_') or talk_kind(_fs_t.get('status')) not in LIVE_KINDS:
            continue
        for _fs_part in re.split(r'\s*(?:&|,|\band\b)\s*', _fs_n):
            if _fs_part.strip():
                _fs_names.add(' '.join(_fs_part.casefold().split()))
    _fs_folder = os.path.basename(os.path.abspath('.'))
    _fs_raw = _final_attendees(_fs_folder, context, fetch=True)
    _fs_att = _attendees_shown(_fs_raw)
    context['speakers_display'] = len(_fs_names) or context.get('speakers')
    context['attendees_display'] = _fs_att or ('%s+' % str(context.get('attendees') or '').rstrip('+'))
    context['stats_final'] = True
    print("Final stats: %s speakers (estimate %s), %s attendees (estimate %s, going %s)" % (
        context['speakers_display'], context.get('speakers'), context['attendees_display'], context.get('attendees'),
        'unknown' if _fs_raw is None else _fs_raw))

_ob_date = str(context.get('date_string', ''))
context['onboarding_event'] = {
    'brand':         str(context.get('brand_key') or context.get('brand_name', '')).lower(),   # brand_key: short form-backend key where the brand name is several words (PEC: pec)
    'brand_name':    context.get('brand_name', ''),
    'slug':          _ob_slug,
    'event_name':    _ob.get('event_name') or _ob_event_name(_ob_slug, context.get('city_name'), context.get('brand_name', '')),
    'city':          context.get('city_name') or _ob_slug_parts(_ob_slug)[1],
    'date':          _ob_date,
    'month_day':     re.sub(r',\s*\d{4}\s*$', '', _ob_date),
    'event_url':     context.get('base_path', '') + _ob_slug + '/',
    'tickets_url':   context.get('base_path', '') + _ob_slug + '/#tickets',
    'venue_name':    _ob.get('venue_name') or _ob_vname or context.get('location_string', ''),
    'venue_address': _ob.get('venue_address') or _ob_vaddr or context.get('location_string', ''),
    'attendees':     context.get('attendees') or 0,
    'is_free':       bool(context.get('luma_is_free')),   # Luma says the ticket is free -> onboarding email skips the ticket codes
    'youtube_url':   context.get('youtube_url', ''),
    'calendly_url':  context.get('calendly_sponsor_url', ''),
    'slot_minutes':  int(_ob.get('slot_minutes', 30) or 30),
    'dinner':        str(_ob.get('dinner', 'TBC')),
    'extra':         str(_ob.get('extra', '') or ''),
}
print("Onboarding: %s | %s | %s" % (context['onboarding_event']['event_name'], _ob_vname or '(no <h4> in venue.html)', _ob_vaddr or '-'))
# ── END SPEAKER ONBOARDING ──────────────────────────────────────────────────

# ── SPEAKER FAST TRACK: facts for the hidden /fasttrack/ page (speaker submits talk + headshot) ──
context.setdefault('fasttrack_form_url', '')
_ft_src = context['onboarding_event']
context['fasttrack_event'] = {k: _ft_src[k] for k in ('brand', 'brand_name', 'slug', 'event_name', 'city', 'date', 'event_url')}
context['fasttrack_event']['cfp_url'] = str(context.get('cfp_url', '') or '')
context['fasttrack_event']['cfp_open'] = bool(context.get('cfp_open', True))   # closed CFP is not advertised on the fast-track page
# ── END SPEAKER FAST TRACK ──────────────────────────────────────────────────

# ── SPEAKER WAITLIST (Marek 2026-09-22): facts for the hidden /waitlist/ page - the fast track form for people we
# reached out to after the lineup filled up (dark page, same fields; backend "Speaker waitlist" script) ──
context.setdefault('waitlist_form_url', '')
context['waitlist_event'] = dict(context['fasttrack_event'])
_wl_luma = str(context.get('luma_evt') or '').strip()
context['waitlist_event']['rsvp_url'] = ('https://lu.ma/event/' + _wl_luma) if _wl_luma else (context['waitlist_event']['event_url'] + '#tickets')
# ── END SPEAKER WAITLIST ────────────────────────────────────────────────────

# ── VIDEO RELEASE (Marek 2026-11-27): the LIVE factory uploads every talk private and YouTube makes it public 5 weeks
# after the event at 09:00 local, so a talk page shows no player before then (a private video says "unavailable").
# metadata.yml video_release (an ISO time) overrides the date; the daily build shows the players the morning after.
# The rule is videos_at in ../_build/event_time.py, the home page reads the same one.
_vr_at = _event_time.videos_at(context)
def _videos_out():
    return _vr_at is None or datetime.datetime.now(datetime.timezone.utc) >= _vr_at
# ── END VIDEO RELEASE ───────────────────────────────────────────────────────


# ── PREMIERE COUNTDOWN (Marek 2026-11-28): "a timer like in conf42, suggesting the videos are uploaded, but they are
# waiting for 5 weeks after the event - putting us in a spot where people are like 'oh ok, so they do it on purpose and
# we can watch 5 weeks later, OR WE SHOULD ATTEND'". The release moment (the same rule as _videos_out) for the
# countdown, and the next event to attend live (same city first) from home/metadata.yml.
def _next_live():
    import os as _o
    try:
        with open('../home/metadata.yml', encoding='utf-8') as _f:
            _hm = yaml.load(_f, Loader=yaml.FullLoader) or {}
    except (OSError, yaml.YAMLError):
        return None
    _here = _o.path.basename(_o.getcwd())
    _city = re.sub(r'^\d{4}-|-q\d$', '', _here)
    _ahead = []
    for _e in _hm.get('events') or []:
        _url = str((_e or {}).get('url') or '')
        _folder = _url.strip('./').rstrip('/')
        if not _url.startswith('./') or not _folder or _folder == _here:
            continue
        try:
            with open('../' + _folder + '/metadata.yml', encoding='utf-8') as _f:
                _m = yaml.load(_f, Loader=yaml.FullLoader) or {}
            _s = datetime.datetime.fromisoformat(str(_m.get('start_time') or ''))
        except (OSError, yaml.YAMLError, ValueError):
            continue
        if _s.date() >= datetime.date.today():
            _ahead.append((_city not in _folder, _s.date(), _e.get('name') or _folder, '../' + _folder + '/'))
    if not _ahead:
        return None
    _ahead.sort()
    return {'name': _ahead[0][2], 'url': _ahead[0][3]}


context['videos_waiting'] = bool(_vr_at) and not _videos_out() and \
    any((t.get('YouTube') or '').strip() for t in talks_raw)
context['video_release_iso'] = _vr_at.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if _vr_at else ''
context['video_release_text'] = (_vr_at.astimezone(datetime.timezone.utc).strftime('%A %d %B, %H:%M UTC')
                                 if _vr_at else '')
context['next_live'] = _next_live() if context['videos_waiting'] else None
# ── END PREMIERE COUNTDOWN ──────────────────────────────────────────────────

# NO RECORDING: _db/no_recording.txt, one speaker name per line (as in talks.csv; "X (2)" = their second talk), written by
# the LIVE factory once a whole event is delivered. A YouTube link in talks.csv always wins: a talk found later just ships.
_no_recording, _nr_seen = set(), {}
if os.path.isfile('_db/no_recording.txt'):
    with open('_db/no_recording.txt', encoding='utf-8') as _f:
        _no_recording = {_l.strip() for _l in _f if _l.strip() and not _l.startswith('#')}

# pick up the ids & photos
for i, talk in enumerate(talks_raw):
    talk["id"] = str(i)
    talk["kind"] = talk_kind(talk.get("status"))
    talk["pill"], talk["title_display"] = talk_pill(talk)
    photo = talk.get("photo")
    if photo and not os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "speakers", photo)):
        print("WARN: headshot %r for %s is not in speakers/ - no photo on the site or the cards" % (photo, talk.get("name")))
        photo = None   # no headshot = no photo at all, never a broken placeholder (Marek 2026-10-09)
    if photo:
        talk["photo_url"] = "../speakers/" + photo
    else:
        talk["photo_url"] = talk.get("avatar")
    # its own page and its line in the About panel: every talk, and an agenda row with a talk's status ("_Conference Introduction_",
    # keynote), but not a name still to be found
    talk["has_page"] = is_talk(talk) or (talk["kind"] in LIVE_KINDS and str(talk.get("name") or "").strip().startswith("_"))
    talk["short_url"] = generate_talk_url(talk)
    yt = (talk.get("YouTube") or "").strip()
    if yt:
        m = re.search(r'(?:youtu\.be/|youtube\.com/watch\?v=|youtube\.com/embed/)([\w-]+)', yt)
        talk["youtube_embed_url"] = "https://www.youtube.com/embed/" + m.group(1) if m else ""
    else:
        talk["youtube_embed_url"] = ""
    # uploaded but still private (VIDEO RELEASE above): the pages show a premiere countdown instead of the player and
    # the Watch buttons; both are in the page and appear by themselves at the release moment (no rebuild needed)
    talk["video_waiting"] = bool(yt) and not _videos_out()
    # NO RECORDING (Marek 2026-12-23): a talk confirmed to have none gets a grey "No recording" button in place of Watch
    _nr_name = (talk.get("name") or "").strip()
    _nr_seen[_nr_name] = _nr_seen.get(_nr_name, 0) + 1
    talk["no_recording"] = not yt and (
        _nr_name if _nr_seen[_nr_name] == 1 else "%s (%d)" % (_nr_name, _nr_seen[_nr_name])) in _no_recording
    # smart line-breaking for speaker names on cards
    # split on ", " and " & " keeping separators, one name per line
    name = (talk.get("name") or "").strip()
    MAX_SINGLE = 20  # if any part exceeds this, skip formatting
    # split into tokens: [name, separator, name, separator, name, ...]
    tokens = re.split(r'(,\s+|\s+&\s+)', name)
    names = [tokens[k] for k in range(0, len(tokens), 2)]
    seps = [tokens[k] for k in range(1, len(tokens), 2)]
    if len(names) > 1 and all(len(n.strip()) <= MAX_SINGLE for n in names):
        result = names[0]
        for k, sep in enumerate(seps):
            sep = sep.strip()
            if sep == '&':
                result += "<br>&amp; " + names[k + 1]
            else:
                # comma: put comma on current line, next name on new line
                result += ",<br>" + names[k + 1]
        talk["display_name"] = result
    else:
        talk["display_name"] = name

# sort into talks (in a track: talk + workshop) and keynotes (plenary at the start of the day);
# drafts and anything else stay out of the build
talks = [talk for talk in talks_raw if talk["kind"] in ('talk', 'workshop')]
keynotes = [talk for talk in talks_raw if talk["kind"] == 'keynote']
_drafts = [talk for talk in talks_raw if talk["kind"] == 'draft']
if _drafts:
    print("Drafts left out of the build (status draft): %d" % len(_drafts))
context["talks"] = talks
context["keynotes"] = keynotes

# ── LONGER SESSIONS ──────────────────────────────────────────────────────────
# A 60/90/120-minute session goes into the sheet as the same talk (same
# speaker, same title) in 2/3/4 consecutive rows of one track. Merge each such
# run into its first row: that row's duration becomes the sum of the rows'
# durations and "slots" counts them. A break between two rows ends a run.
# The schedule is still built from every row (_talk_rows), because the
# breaks' "talks_before" counts sheet rows; the merged-away rows are dropped
# after the breaks go in. Everything else (pages, modals, counts) sees each
# session once.
# HELLO INTRO (Marek 2026-11-08): the intro is built in (see HELLO INTRO below the break sync), so an old "Hello ..."
# entry in metadata breaks is dropped; its talks_before moves on to the next break, so every other break stays put
# hello_in_breaks: true in metadata (a finished event that listed its own Hello slot, e.g. PLATFORMday San Francisco
# 2026 Q4 at 13:10): that slot stays where it was and nothing is built in, so the published schedule is the one held.
_hello_bl = [] if context.get("hello_in_breaks") else (context.get("breaks") or [])
for _hi in range(len(_hello_bl) - 1, -1, -1):
    if re.match(r"\s*hello\b", str(_hello_bl[_hi].get("title", "")), re.I):
        _hello_old = _hello_bl.pop(_hi)
        if _hi < len(_hello_bl) and int(_hello_old.get("talks_before") or 0) > 0:
            _hello_bl[_hi]["talks_before"] = int(_hello_bl[_hi].get("talks_before") or 0) + int(_hello_old["talks_before"])
_break_cuts = set()
_rows_before = 0
for _brk in context.get("breaks") or []:
    # negative talks_before = a break between keynotes, not between track rows
    _rows_before += max(int(_brk.get("talks_before") or 0), 0)
    _break_cuts.add(_rows_before)
_rows_by_track = {}
for _talk in talks:
    _rows_by_track.setdefault(_talk.get("track"), []).append(_talk)
for _track_key, _track_rows in _rows_by_track.items():
    _lead = None
    for _pos, _talk in enumerate(_track_rows, _toff(_track_key)):
        _raw = _talk.get("duration")
        _minutes = int(_raw) if _raw is not None and _raw != "" else DEFAULT_TALK_DURATION
        if (_lead is not None and (_pos <= 0 or _pos not in _break_cuts)
                and _talk.get("name", "").strip() == _lead.get("name", "").strip()
                and _talk.get("title", "").strip() == _lead.get("title", "").strip()):
            _talk["merged_into"] = _lead["id"]
            _lead["slots"] += 1
            _lead["duration"] += _minutes
        else:
            _lead = _talk
            _talk["slots"] = 1
            _talk["duration"] = _minutes
_talk_rows = list(talks)
talks[:] = [t for t in talks if not t.get("merged_into")]
_merged_ids = {t["id"] for t in _talk_rows if t.get("merged_into")}
# ── END LONGER SESSIONS ──────────────────────────────────────────────────────

# ── ABOUT THE CONFERENCE (expandable blurb + "Topics so far") ────────────────
# Brand blurb + topic categories live in the repo-root about.yaml (not synced);
# talks are keyword-matched into categories at build time.
import os as _os_about
_about_config = {}
if _os_about.path.exists('../about.yaml'):
    with open('../about.yaml', encoding='utf-8') as _f:
        _about_config = yaml.load(_f, Loader=yaml.FullLoader) or {}
context["about_blurb"] = _about_config.get("blurb", "")

def _about_kw_rx(kw):
    # keywords of <=3 chars match whole words only (plus optional plural "s");
    # longer keywords are prefix matches anchored at a word boundary
    kw = kw.strip().lower()
    if len(kw) <= 3:
        return re.compile(r'\b' + re.escape(kw) + r's?\b')
    return re.compile(r'\b' + re.escape(kw))

_about_talks, _about_seen = [], set()
for _t in talks + keynotes:
    _about_title = (_t.get("title") or "").strip()
    if _t["has_page"] and _about_title and _about_title.lower() not in _about_seen:
        _about_seen.add(_about_title.lower())
        _about_talks.append(_t)

_about_companies = []
_about_dropped = []
if len(_about_talks) >= 3:
    _about_seen_orgs = set()
    for _t in _about_talks:
        _raw = (_t.get("organization") or "")
        _kept = company_parts(_raw)
        if _raw.strip() and _kept != [_raw.strip()] and _raw.strip() not in _about_dropped:
            _about_dropped.append(_raw.strip())
        for _org in _kept:
            _org_l = _org.lower()
            if 'university' not in _org_l and _org_l not in _about_seen_orgs:
                _about_seen_orgs.add(_org_l)
                _about_companies.append(_org)
    if _about_dropped:
        print("About panel: cleaned organizations (titles, ex-employers, legal suffixes): " + "; ".join(_about_dropped))
    _about_companies.sort(key=lambda s: s.lower())
context["about_companies"] = _about_companies
# "more talks soon" shows while confirmed talks are below 60% of the event's
# intended speaker count (metadata `speakers`, e.g. "30+"); fallback cutoff 7; never on a finished event
_about_target = str(context.get("speakers", "")).replace("+", "").strip()
try:
    _about_target = int(_about_target)
except ValueError:
    _about_target = 0
_about_more_cut = math.ceil(_about_target * 0.6) if _about_target > 0 else 7
context["about_more_soon"] = len(_about_talks) < _about_more_cut and not _event_over()

_about_topics = []
_about_cats = _about_config.get("categories") or []
if len(_about_talks) >= 3 and _about_cats:
    _about_buckets = [[] for _c in _about_cats]
    _about_misc = []
    for _t in _about_talks:
        _hay_title = _t["title"].strip().lower()
        _hay_abs = (_t.get("abstract") or "").lower()
        _about_title_disp = _t["title_display"]
        _about_entry = {
            "title": _about_title_disp,
            "url": ((_t.get("short_url") or "").replace(".html", "") + ".html#speakers-section") if _t.get("short_url") else "",
        }
        _best_i, _best_score = None, 0
        for _ci, _cat in enumerate(_about_cats):
            _score = 0
            for _kw in _cat.get("keywords") or []:
                # title hit = 3 pts, abstract hit = 1 pt; phrases count double
                _w = 2 if " " in str(_kw).strip() else 1
                _rx = _about_kw_rx(str(_kw))
                if _rx.search(_hay_title):
                    _score += 3 * _w
                elif _rx.search(_hay_abs):
                    _score += _w
            if _score > _best_score:
                _best_i, _best_score = _ci, _score
        if _best_i is None:
            _about_misc.append(_about_entry)
        else:
            _about_buckets[_best_i].append(_about_entry)
    _about_topics = [{"category": _c["name"], "talks": _about_buckets[_ci]}
                     for _ci, _c in enumerate(_about_cats) if _about_buckets[_ci]]
    if _about_misc:
        _about_topics.append({"category": "...and more", "talks": _about_misc})
context["about_topics"] = _about_topics
# ── END ABOUT THE CONFERENCE ─────────────────────────────────────────────────

# we order the tracks in how they appear in the CSV file
tracks_ordered = []
# all talks sorted in tracks (every sheet row: see LONGER SESSIONS)
tracks = dict()
# multi-day events (Marek 2026-10-20, Campinas 2026: one track over two days, "track" 1 on both days, "day" 1 / 2):
# the schedule splits days by track order (tracks / days per day), so a track value used on several days becomes one
# track per day, "1 (day 2)" etc., in day order. Track values that differ per day (Paris "day1" / "day2") are untouched.
_tk_days = max(1, int(context.get("days") or 1))
_tk_seen = {}
for talk in _talk_rows:
    _tk_seen.setdefault(talk.get("track"), set()).add(str(talk.get("day") or "").strip())
_tk_split = _tk_days > 1 and any(len(v) > 1 for v in _tk_seen.values())
for talk in _talk_rows:
    track = talk.get("track")
    if _tk_split and len(_tk_seen[track]) > 1:
        track = "%s (day %s)" % (track, str(talk.get("day") or "").strip() or "1")
    if track not in tracks:
        tracks[track] = []
        tracks_ordered.append(track)
    tracks[track].append(talk)
if _tk_split:
    _tk_day = lambda k: int(str(tracks[k][0].get("day") or "1").strip() or 1) if str(tracks[k][0].get("day") or "1").strip().isdigit() else 1
    tracks_ordered.sort(key=_tk_day)
# metadata.yml may declare the planned track count ("tracks: N") - that wins
# for display so pages show the plan before talks are announced
_planned_tracks = context.get("tracks") if isinstance(context.get("tracks"), int) else None
context["tracks"] = tracks_ordered
context["tracks_display"] = _planned_tracks or max(len(tracks_ordered), 1)

# no keynotes (Marek 2026-10-06): the opening "Coffee break" (the break before the first talk) becomes "Registration and
# coffee" - without a plenary to open the day, that slot is when people arrive and register. On multi-track events the
# Hello intro sits in that same opening group (Marek 2026-11-06: intro + coffee before the second track launches); without
# keynotes registration comes first, so the intro waits until people are in.
if not keynotes:
    _bl = context.get("breaks") or []
    _lead = []
    for _b in _bl:
        if _b.get("opening"):
            continue
        if int(_b.get("talks_before") or 0) != 0:
            break
        _lead.append(_b)
    _cof = next((b for b in _lead if str(b.get("title", "")).strip().lower() == "coffee break"), None)
    if _cof is not None:
        _cof["title"] = "Registration and coffee"
        if _lead[0] is not _cof:
            _bl.remove(_cof)
            _bl.insert(_bl.index(_lead[0]), _cof)
# insert breaks & wrap up into each track
# a break with a NEGATIVE talks_before (-1, -2, ...) splits the keynotes instead:
# it lands after that many keynotes of each day (e.g. -2 = after keynote 2), on
# every track; the usual talks_before: 0 break still follows the last keynote
breaks = context.get("breaks") or []
for _bi, _brk in enumerate(breaks):
    _brk["_brk_idx"] = _bi
keynote_breaks = [b for b in breaks if int(b.get("talks_before") or 0) < 0]
# an "opening: true" break (e.g. Doors open) comes before the first keynote on every track and
# ENDS at start_time, so start_time stays the first keynote (countdown, calendar, cfp.ninja)
# and the day starts that many minutes earlier (Marek 2026-10-28, SREday Amsterdam 2026 Q4)
opening_breaks = [b for b in breaks if b.get("opening")]
_opening_minutes = sum(int(b.get("duration") or 0) for b in opening_breaks)
for track in tracks_ordered:
    # TRACK OFFSET: x empty slots ahead of the first talk (dropped with the keynote placeholders, once the times are in)
    _off = _toff(track)
    old_order = [dict(placeholder=True, duration=DEFAULT_TALK_DURATION) for _ in range(max(_off, 0))] + tracks[track]
    _extra = max(-_off, 0)
    new_order = []
    offset = 0
    for brk in breaks:
        if brk in keynote_breaks or brk in opening_breaks:
            continue
        _n = int(brk.get("talks_before") or 0)   # a break without a number ("Doors open") sits before everything
        if _extra and _n > 0:                     # negative offset: the first block takes x more rows
            _n, _extra = _n + _extra, 0
        for i in range(_n):
            if offset < len(old_order):
                new_order.append(old_order[offset])
                offset += 1
        # copy because we'll be modifying times on these
        new_order.append(brk.copy())
    while offset < len(old_order):
        new_order.append(old_order[offset])
        offset += 1
    new_order.append(dict(
        title="Wrap up",
        comment=context.get("wrap_up_comment") or "Scan each other's QR codes & head to a nearby pub!",   # metadata wrap_up_comment: the event's own line
        duration=0,
    ))
    # negative offset: the track starts x slots into the opening break(s), shortened from the end (gone at 0 min)
    if _off < 0:
        _lead_n = 0
        while _lead_n < len(new_order) and "_brk_idx" in new_order[_lead_n] and not new_order[_lead_n].get("name"):
            _lead_n += 1
        _cut = -_off * DEFAULT_TALK_DURATION
        for _b in reversed(new_order[:_lead_n]):
            _take = min(_cut, int(_b.get("duration") or 0))
            _b["duration"] = int(_b.get("duration") or 0) - _take
            _cut -= _take
        new_order = [b for b in new_order[:_lead_n] if b["duration"] > 0] + new_order[_lead_n:]
    # the breaks are placed by sheet row; now each longer session is one item
    tracks[track] = [t for t in new_order if not t.get("merged_into")]

# insert keynotes or placeholders
for i, track in enumerate(tracks_ordered):
    current_day = (i // len(context.get("rooms"))) + 1
    prepend = []
    for talk in keynotes:
        if talk.get("day") == str(current_day):
            if i % len(context.get("rooms")) == 0:
                prepend.append(talk)
            else:
                prepend.append(dict(
                    placeholder=True,
                    duration=talk.get("duration"),
                ))
    # keynote-splitting breaks (negative talks_before), deepest split first so
    # earlier insert positions stay valid; only when keynotes follow the break
    for brk in sorted(keynote_breaks, key=lambda b: int(b["talks_before"])):
        _after = -int(brk["talks_before"])
        if _after < len(prepend):
            prepend.insert(_after, brk.copy())
    tracks[track] = [b.copy() for b in opening_breaks] + prepend + tracks[track]

# insert times & durations
for track in tracks:
    current_time = datetime.datetime.fromisoformat(context.get("start_time")) - timedelta(minutes=_opening_minutes)
    for talk in tracks[track]:
        raw = talk.get("duration")
        talk["duration"] = int(raw) if raw is not None and raw != "" else DEFAULT_TALK_DURATION
        talk["start_time"] = current_time
        talk["end_time"] = current_time + timedelta(minutes=talk["duration"])
        current_time += timedelta(minutes=talk["duration"])

# synchronize break times across tracks (matched by position in metadata
# `breaks`, so two breaks may share a title, e.g. two coffee breaks)
for brk in breaks:
    brk_idx = brk["_brk_idx"]
    max_time = None
    for track in tracks:
        for talk in tracks[track]:
            if talk.get("_brk_idx") == brk_idx and not talk.get("name"):
                if max_time is None or talk["start_time"] > max_time:
                    max_time = talk["start_time"]
    if max_time is not None:
        for track in tracks:
            for i, talk in enumerate(tracks[track]):
                if talk.get("_brk_idx") == brk_idx and not talk.get("name"):
                    talk["start_time"] = max_time
                    current = max_time + timedelta(minutes=talk["duration"])
                    for j in range(i + 1, len(tracks[track])):
                        tracks[track][j]["start_time"] = current
                        current += timedelta(minutes=tracks[track][j]["duration"])
                    break

# TRACK OFFSET: a track with an offset wraps up with the rest of its day, not when its own talks run out
_wd = max(len(tracks_ordered) // max(int(context.get("days") or 1), 1), 1)
for _ti, _track in enumerate(tracks_ordered):
    if _toff(_track) and tracks[_track] and tracks[_track][-1].get("title") == "Wrap up":
        _same_day = tracks_ordered[_wd * (_ti // _wd):_wd * (_ti // _wd + 1)]
        tracks[_track][-1]["start_time"] = max(tracks[t][-1]["start_time"] for t in _same_day if tracks[t])

# ── HELLO INTRO (Marek 2026-11-08) ───────────────────────────────────────────
# Every day gets "Hello <city>!!! - short Intro to <brand>", 10 minutes carved out of a break that is already there, so
# the listed breaks keep their even lengths (coffee 30, lunch 60) and the talks their even start times. It is never a
# metadata break and can't be moved. We present before people split into rooms:
# - one track that day: the first 10 minutes of the first lunch break
# - several tracks: the last coffee break that ends before a second room starts its first talk (so an offset track
#   still gets the intro in the morning); no coffee break before the split = the last break before it
# A doors open / registration break (people still arriving) gives its LAST 10 minutes instead of the first.
# Not with a 3rd-party schedule (schedule_embed): that agenda is the real one, nor with hello_in_breaks: true (the
# event's own Hello break is kept as listed). Light blue in every schedule view.
HELLO_MINUTES = 10
_hello_rooms = context.get("rooms") or []
_hello_where = str(_hello_rooms[0]).strip() if _hello_rooms else ""
_hello_where = _hello_where[:1].upper() + _hello_where[1:]
_hello_title = "Hello %s!!! - short Intro to %s" % (str(context.get("city_name") or "").strip(), str(context.get("brand_name") or "").strip())
if context.get("city_name") and not context.get("schedule_embed") and not context.get("hello_in_breaks"):
    _hello_pd = max(len(tracks_ordered) // max(int(context.get("days") or 1), 1), 1)
    for _hello_d in range(0, len(tracks_ordered), _hello_pd):
        _hello_day = [t for t in tracks_ordered[_hello_d:_hello_d + _hello_pd] if tracks[t]]
        _hello_brks = {}
        for _t in _hello_day:
            for _x in tracks[_t]:
                if "_brk_idx" in _x and not _x.get("name") and int(_x.get("duration") or 0) > HELLO_MINUTES:
                    _hello_brks.setdefault(_x["_brk_idx"], _x)
        _hello_cands = sorted(_hello_brks.values(), key=lambda x: x["start_time"])
        if len(_hello_day) == 1:
            _hello_pick = next((x for x in _hello_cands if "lunch" in str(x.get("title", "")).lower()), None)
        else:
            _hello_firsts = sorted(min(x["start_time"] for x in tracks[t] if x.get("name"))
                                   for t in _hello_day if any(x.get("name") for x in tracks[t]))
            _hello_split = _hello_firsts[1] if len(_hello_firsts) > 1 else None
            _hello_before = [x for x in _hello_cands if _hello_split is None
                             or x["start_time"] + timedelta(minutes=int(x["duration"])) <= _hello_split]
            _hello_pick = next((x for x in reversed(_hello_before) if "coffee" in str(x.get("title", "")).lower()),
                               _hello_before[-1] if _hello_before else None)
        if _hello_pick is None:
            continue
        _hello_last = bool(_hello_pick.get("opening")) or bool(re.search(r"doors open|registration", str(_hello_pick.get("title", "")), re.I))
        for _t in _hello_day:
            for _i, _x in enumerate(tracks[_t]):
                if _x.get("_brk_idx") == _hello_pick["_brk_idx"] and not _x.get("name"):
                    _x["duration"] = int(_x["duration"]) - HELLO_MINUTES
                    _h = dict(title=_hello_title, comment=_hello_where, duration=HELLO_MINUTES, hello=True)
                    if _hello_last:
                        _h["start_time"] = _x["start_time"] + timedelta(minutes=_x["duration"])
                        tracks[_t].insert(_i + 1, _h)
                    else:
                        _h["start_time"] = _x["start_time"]
                        _x["start_time"] = _x["start_time"] + timedelta(minutes=HELLO_MINUTES)
                        tracks[_t].insert(_i, _h)
                    _h["end_time"] = _h["start_time"] + timedelta(minutes=HELLO_MINUTES)
                    _x["end_time"] = _x["start_time"] + timedelta(minutes=_x["duration"])
                    break
# ── END HELLO INTRO ──────────────────────────────────────────────────────────

# compute schedule time bracket
schedule_start = datetime.datetime.fromisoformat(context.get("start_time")) - timedelta(minutes=_opening_minutes)
schedule_end = schedule_start
for track in tracks:
    for talk in tracks[track]:
        end = talk["start_time"] + timedelta(minutes=talk["duration"])
        if end > schedule_end:
            schedule_end = end
context["schedule_time_bracket"] = (
    schedule_start.strftime('%I:%M%p').lstrip('0').replace(':00', '')   # no leading zero, portable (Windows has no %-I)
    + " - "
    + schedule_end.strftime('%I:%M%p').lstrip('0').replace(':00', '')
)

# remove placeholders
for track in tracks:
    tracks[track] = [t for t in tracks[track] if not t.get("placeholder")]

# longer sessions in the table view: the table has one row per distinct start
# time in a day, so a session spans every row inside [start, end), and those
# later rows leave its track's cell out (covered_slots)
covered_slots = {track: set() for track in tracks}
_days = int(context.get("days") or 1)
_per_day = max(len(tracks_ordered) // _days, 1)
# one track a day: the schedule has no Table view (Marek 2026-10-17: "Normal and compact are enough")
context["tracks_per_day"] = _planned_tracks or _per_day
for _day in range(_days):
    _day_tracks = tracks_ordered[_per_day * _day:_per_day * (_day + 1)]
    _times = sorted({t["start_time"].strftime('%H:%M') for tr in _day_tracks for t in tracks[tr]})
    for _track in _day_tracks:
        for _talk in tracks[_track]:
            if (_talk.get("slots") or 1) < 2:
                continue
            _end = _talk["start_time"] + timedelta(minutes=_talk["duration"])
            _start_label = _talk["start_time"].strftime('%H:%M')
            _talk["end_label"] = _end.strftime('%H:%M')
            _inside = [x for x in _times if _start_label <= x < _talk["end_label"]]
            _talk["row_span"] = len(_inside)
            covered_slots[_track].update(x for x in _inside if x != _start_label)
context["covered_slots"] = covered_slots

context["talks_by_tracks"] = tracks
print("Loaded %d confirmed talks in %d tracks: %s" % (len(context["talks"]), len(tracks), tracks.keys()))

# template each talk page for the event (a longer session's extra rows share
# its page). Only rows on the schedule get a page: drafts and declined rows
# must not leak into the sitemap.
_talk_pages = []
for talk in talks_raw:
    if talk["id"] in _merged_ids:
        continue
    if not talk["has_page"]:
        print("Skipping talk subpage %s (status '%s', name '%s')" % (talk.get("short_url"), talk.get("status", ""), talk.get("name", "")))
        continue
    print("Generating talk subpage %s" % (talk.get("short_url")))
    _talk_pages.append(talk)                                 # written once the YouTube thumbnails are named (see og:image below)
    SITEMAP_URLS.append((talk.get("short_url").replace(".html",""), 0.75))

# ── SPONSORSHIP PAGE ─────────────────────────────────────────────────────────
import os as _os
import glob as _glob

COMPANY_DISPLAY_NAMES = {
    # Acronyms / all-caps
    'aws': 'AWS', 'ibm': 'IBM', 'ing': 'ING', 'sap': 'SAP', 'hp': 'HP',
    'hcltech': 'HCLTech', 'iacconf': 'IaCConf',
    # Brand casing
    'cast ai': 'CAST AI', 'pagerduty': 'PagerDuty', 'clickhouse': 'ClickHouse',
    'datadog': 'Datadog', 'openobserve': 'OpenObserve', 'maibornwolff': 'MaibornWolff',
    'stormforge': 'StormForge', 'env0': 'env0', 'posthog': 'PostHog',
    'ilert': 'iLert', 'rootly': 'Rootly', 'spacelift': 'Spacelift',
    'new relic': 'New Relic', 'monday.com': 'Monday.com', 'devit': 'DevIT',
    'devitjobs': 'DevITjobs', 'victoriametrics': 'VictoriaMetrics',
    'linearb': 'LinearB',
}

def _normalize_company_name(raw):
    return COMPANY_DISPLAY_NAMES.get(raw.strip().lower(), raw.strip())

def sponsor_name(s):
    """A sponsor's name for its logo's alt text: metadata name, else the logo file's name ("cast_ai.png" -> "CAST AI")."""
    s = s or {}
    if str(s.get('name') or '').strip():
        return str(s['name']).strip()
    _stem = re.sub(r'\.[a-z0-9]+$', '', str(s.get('logo') or '').strip().lower())
    if _stem in _SPONSOR_NAMES:
        return _SPONSOR_NAMES[_stem]
    return _normalize_company_name(re.sub(r'[-_]+', ' ', _stem).title()) if _stem else ''
_SPONSOR_NAMES = {   # logo files whose name is not the company's own spelling
    'cockroachlabs': 'Cockroach Labs', 'grafanalabs': 'Grafana Labs', 'houseofai': 'House of AI', 'incidentfox': 'IncidentFox',
    'aifrontiers': 'AI Frontiers', 'aigeeks': 'AI Geeks', 'gdg_london': 'GDG London', 'gdg-london': 'GDG London',
    'gdg_warsaw': 'GDG Warsaw', 'microsoftazure': 'Microsoft Azure', 'gitnation': 'GitNation', 'newrelic': 'New Relic',
    'freecodecamp-london': 'freeCodeCamp London', 'jug-amsterdam': 'JUG Amsterdam', 'kube_careers': 'Kube Careers',
    'kube_events': 'Kube Events', 'kube-events': 'Kube Events', 'dev_events': 'dev.events', 'devevents': 'dev.events',
    'devit_black': 'DevIT', 'devit-usa': 'DevIT', 'iacconf': 'IaCConf', 'pec': 'Prompt Engineering Conference',
    'netdata': 'Netdata', 'neubird': 'NeuBird', 'stackgen': 'StackGen', 'runwhen': 'RunWhen', 'nofire': 'NoFire',
    'hcltech': 'HCLTech', 'bigpanda': 'BigPanda', 'cncfpune': 'CNCF Pune', 'cloudscore': 'Cloud Score', 'gogoai': 'gogoai.dev', 'nudgebee': 'NudgeBee',
    'oxfordknight': 'Oxford Knight', 'riversafe': 'RiverSafe', 'starterai': 'StarterAI', 'cubixai': 'CubixAI',
    'hockeystick': 'Hockeystick', 'reliaburger': 'Reliaburger',
    'monday': 'Monday.com', 'new relic': 'New Relic',
    'aiproductivityhub': 'AI Productivity Hub', 'aliengiraffe': 'AlienGiraffe', 'arf': 'ARF', 'aws porto': 'AWS Porto User Group',
    'aws-girls-uruguay': 'AWS Girls User Group Uruguay', 'beeechoo': 'Bee Echoo', 'ccub': 'Cámara de Comercio Uruguay-Bolivia',
    'chennaisre': 'Chennai SRE', 'city-js': 'CityJS', 'data': 'DATA', 'devops braga': 'DevOps Braga', 'devops lisbon': 'DevOps Lisbon',
    'dougbr': 'DOUG Brazil', 'ewake': 'ewake', 'guhatek': 'GuhaTek', 'in10t': 'in10t', 'it-schulungen': 'IT-Schulungen.com',
    'k8sug': 'K8SUG', 'kcd porto': 'KCD Porto', 'ksug.ai': 'KSUG.AI', 'kubespaces': 'KubeSpaces',
    'lisbon genai community': 'Lisbon GenAI Community', 'london-agentic-ai-meetup': 'London Agentic AI Meetup',
    'london-pytorch': 'London PyTorch Meetup', 'misri': 'Misri IT Solutions', 'nl_meetup': 'Site Reliability Engineering NL Meetup',
    'osopardo': 'Oso Pardo', 'owu': 'OWU', 'pe-norway-full': 'Prompt Engineering Norway', 'prompt-hub': 'PromptHub',
    'qubit': 'Qubit Labs', 'rebelnuts': 'Rebel Nuts', 'rtfm': 'RTFM', 'seattlesystems': 'Seattle Systems', 'senser-tech': 'Senser',
    'srecommunitycoimbatore': 'SRE Community Coimbatore', 'srehyderabadi': 'SRE@Hyderabadi', 'stackroute': 'StackRoute',
    'synvert xgeeks': 'synvert xgeeks', 'techleadconf': 'TechLead Conf', 'terasky': 'TeraSky', 'truffleroot': 'truffleroot',
    'ttthinking': 'ttthinking', 'unpack': 'unpack.tech', 'venquis': 'Venquis Group', 'wildmoose': 'Wild Moose', 'withjamie': 'withjamie',
}
env.filters["sponsor_name"] = sponsor_name

print(DIVIDER)
print("Generating sponsorship.html")

_sponsorship_config = {}
_sponsorship_yaml = '../sponsorship.yaml'
if _os.path.exists(_sponsorship_yaml):
    with open(_sponsorship_yaml, encoding='utf-8') as _f:
        _sponsorship_config = yaml.load(_f, Loader=yaml.FullLoader)

_current_folder = _os.path.basename(_os.getcwd())
_parts = _current_folder.split('-')
_city_parts = [p for p in _parts
               if not re.match(r'^\d{4}$', p)
               and not re.match(r'^q\d+$', p, re.IGNORECASE)]
_city_slug = '-'.join(_city_parts)

_all_siblings = sorted(_glob.glob('../20*/'))

# ── First edition in this city for the brand? ───────────────────────────────
# True when no sibling folder for the same city has an earlier (year, quarter).
# The sponsorship page then locks the 20% discount on. An explicit
# `first_in_city: true|false` in metadata.yml overrides the folder scan
# (e.g. for history that predates this repo).
def _folder_city_and_when(_name):
    _p = _name.split('-')
    _year = next((int(x) for x in _p if re.match(r'^\d{4}$', x)), 0)
    _q = next((int(x[1:]) for x in _p if re.match(r'^q\d+$', x, re.IGNORECASE)), 0)
    _city = '-'.join(x for x in _p
                     if not re.match(r'^\d{4}$', x)
                     and not re.match(r'^q\d+$', x, re.IGNORECASE))
    return _city, (_year, _q)

_, _current_when = _folder_city_and_when(_current_folder)
if context.get('first_in_city') is not None:
    _first_in_city = bool(context.get('first_in_city'))
else:
    _first_in_city = not any(
        _c == _city_slug and _w < _current_when
        for _c, _w in (_folder_city_and_when(_os.path.basename(_os.path.normpath(_s)))
                       for _s in _all_siblings)
    )

# ── Global stats: all events across all cities ──────────────────────────────
_global_org_counts = {}
_global_speaker_names = set()
_global_sponsors_raw = []
_total_attendees_raw = 0
_total_events = 0

for _gf in _all_siblings:
    # speaker orgs
    _gt_path = _os.path.join(_gf, '_db', 'talks.csv')
    if _os.path.exists(_gt_path):
        for _t in read_csv(_gt_path):
            if talk_kind(_t.get('status')) in LIVE_KINDS:
                _spk_name = (_t.get('name') or _t.get('Name') or '').strip()
                if _spk_name:
                    _global_speaker_names.add(_spk_name)
                _org_raw = _t.get('organization', '').strip()
                for _org in company_parts(_org_raw):
                    if _org:
                        _org_display = _normalize_company_name(_org)
                        _global_org_counts[_org_display] = _global_org_counts.get(_org_display, 0) + 1
    # sponsors & attendee counts
    _gm_path = _os.path.join(_gf, 'metadata.yml')
    if _os.path.exists(_gm_path):
        with open(_gm_path, encoding='utf-8') as _gf2:
            _gm = yaml.load(_gf2, Loader=yaml.FullLoader)
        _global_sponsors_raw.extend(_gm.get('sponsors', []) or [])
        _att_raw = str(_gm.get('attendees', 0)).replace('+', '').strip()
        try:
            _total_attendees_raw += int(_att_raw)
        except ValueError:
            pass
        _total_events += 1

# round speakers (same as home page banner: remainder ≤4 → down, ≥5 → up to next 10)
_global_speaker_count = len(_global_speaker_names)
_spk_rem = _global_speaker_count % 10
_spk_rounded = (_global_speaker_count - _spk_rem) if _spk_rem <= 4 else (_global_speaker_count + (10 - _spk_rem))
_spk_rounded = max(10, _spk_rounded)  # never show 0+ on a fresh brand

# round attendees (same as home page banner: remainder ≥50 → up to next 100, <50 → down)
_att_rem = _total_attendees_raw % 100
_att_rounded = (_total_attendees_raw + (100 - _att_rem)) if _att_rem >= 50 else (_total_attendees_raw - _att_rem)
_total_attendees = f"{_att_rounded}"

# top speaker companies globally — slice after sponsor filtering below
_global_top_companies = sorted(_global_org_counts.items(), key=lambda x: x[1], reverse=True)

# global sponsors — deduplicated, filtering out small/niche logos
_sp_exclude_logos = {
    # Non-sponsor orgs
    'hockeystick.png', 'arf.png', 'ksug.ai.png', 'filmforum.png', 'uhub.png',
    'starterai.png', 'in10t.png',
    # Community partners / meetup groups
    'aws-girls-uruguay.png',
    'pe-norway-full.png', 'gdg-london.jpg', 'london-agentic-ai-meetup.png',
    'angular-london.png', 'freecodecamp-london.png', 'london-pytorch.png',
    'techleadconf.png', 'gitnation.png', 'city-js.png',
    'it-schulungen.png', 'pec.png', 'cubixai.png', 'packt.png',
    'jug-amsterdam.png', 'k8sug.png',
    'kube-events.png', 'kube_events.png', 'kube_careers.png', 'kubespaces.png',
    'gdg_london.png', 'NL_MEETUP.png',
    'chennaisre.png', 'srecommunitycoimbatore.png', 'srehyderabadi.png',
    'aigeeks.png', 'AIFRONTIERS.png', 'houseofai.png',
    'cloud native lisbon.png', 'cloud native porto.png',
    'devops braga.png', 'devops lisbon.png',
    'kcd porto.png', 'leiria tech talks.png', 'viseu tech talks.png',
    'lisbon genai community.png',
    'aws porto.png',
    'synvert xgeeks.png',
    # Sister conferences / job boards
    'IacConf.png', 'DevIT.png', 'DevIT_black.png', 'DevIT-usa.png',
    'devit.png', 'devitjobs.png',
}
_sp_logo_counts = {}
_sp_logo_meta = {}
for _s in _global_sponsors_raw:
    _logo = _s.get('logo', '').strip()
    if _logo and _logo not in _sp_exclude_logos:
        _sp_logo_counts[_logo] = _sp_logo_counts.get(_logo, 0) + 1
        if _logo not in _sp_logo_meta:
            _sp_logo_meta[_logo] = _s
_community_logos = set()
try:
    with open(_os.path.join('..', 'partners.yaml'), encoding='utf-8') as _pf:
        _pl = yaml.safe_load(_pf) or {}
        _community_logos = {str(_p).strip().lower() for _k in ('front_page_partners', 'non_sponsor_orgs') for _p in _pl.get(_k) or []}
except (OSError, AttributeError) as _pe:
    print(f"  WARN partners.yaml: {_pe}")
_global_sponsors = []
for _logo, _count in sorted(_sp_logo_counts.items(), key=lambda x: -x[1]):
    _s = _sp_logo_meta[_logo]
    if _logo.lower() in _community_logos:                # communities are partners, not sponsors (partners.yaml)
        continue
    _sname = sponsor_name(_s)
    _global_sponsors.append({'logo': _logo, 'url': _s.get('url', ''), 'name': _sname})

# one pill per company: two logo files of one sponsor are one sponsor
_global_sponsors = list({_s['name'].strip().lower(): _s for _s in reversed(_global_sponsors)}.values())[::-1]

# filter sponsors out of top companies, then take top 10
_sponsor_names = {s['name'].strip().lower() for s in _global_sponsors if s.get('name')}
_global_top_companies = [(co, cnt) for co, cnt in _global_top_companies if co.strip().lower() not in _sponsor_names][:10]

# ── Timeline: all events from home/metadata.yml ──────────────────────────────
_flag_map = {
    'afghanistan': ('🇦🇫', 'AF', 'Afghanistan'),
    'albania': ('🇦🇱', 'AL', 'Albania'),
    'algeria': ('🇩🇿', 'DZ', 'Algeria'),
    'argentina': ('🇦🇷', 'AR', 'Argentina'),
    'armenia': ('🇦🇲', 'AM', 'Armenia'),
    'australia': ('🇦🇺', 'AU', 'Australia'),
    'austria': ('🇦🇹', 'AT', 'Austria'),
    'azerbaijan': ('🇦🇿', 'AZ', 'Azerbaijan'),
    'bahrain': ('🇧🇭', 'BH', 'Bahrain'),
    'bangladesh': ('🇧🇩', 'BD', 'Bangladesh'),
    'belarus': ('🇧🇾', 'BY', 'Belarus'),
    'belgium': ('🇧🇪', 'BE', 'Belgium'),
    'bolivia': ('🇧🇴', 'BO', 'Bolivia'),
    'bosnia': ('🇧🇦', 'BA', 'Bosnia and Herzegovina'),
    'brazil': ('🇧🇷', 'BR', 'Brazil'),
    'bulgaria': ('🇧🇬', 'BG', 'Bulgaria'),
    'cambodia': ('🇰🇭', 'KH', 'Cambodia'),
    'canada': ('🇨🇦', 'CA', 'Canada'),
    'chile': ('🇨🇱', 'CL', 'Chile'),
    'china': ('🇨🇳', 'CN', 'China'),
    'colombia': ('🇨🇴', 'CO', 'Colombia'),
    'costa rica': ('🇨🇷', 'CR', 'Costa Rica'),
    'croatia': ('🇭🇷', 'HR', 'Croatia'),
    'cyprus': ('🇨🇾', 'CY', 'Cyprus'),
    'czech': ('🇨🇿', 'CZ', 'Czech Republic'),
    'denmark': ('🇩🇰', 'DK', 'Denmark'),
    'ecuador': ('🇪🇨', 'EC', 'Ecuador'),
    'egypt': ('🇪🇬', 'EG', 'Egypt'),
    'estonia': ('🇪🇪', 'EE', 'Estonia'),
    'ethiopia': ('🇪🇹', 'ET', 'Ethiopia'),
    'finland': ('🇫🇮', 'FI', 'Finland'),
    'france': ('🇫🇷', 'FR', 'France'),
    'georgia': ('🇬🇪', 'GE', 'Georgia'),
    'germany': ('🇩🇪', 'DE', 'Germany'),
    'ghana': ('🇬🇭', 'GH', 'Ghana'),
    'greece': ('🇬🇷', 'GR', 'Greece'),
    'guatemala': ('🇬🇹', 'GT', 'Guatemala'),
    'hong kong': ('🇭🇰', 'HK', 'Hong Kong'),
    'hungary': ('🇭🇺', 'HU', 'Hungary'),
    'iceland': ('🇮🇸', 'IS', 'Iceland'),
    'india': ('🇮🇳', 'IN', 'India'),
    'indonesia': ('🇮🇩', 'ID', 'Indonesia'),
    'iran': ('🇮🇷', 'IR', 'Iran'),
    'iraq': ('🇮🇶', 'IQ', 'Iraq'),
    'ireland': ('🇮🇪', 'IE', 'Ireland'),
    'israel': ('🇮🇱', 'IL', 'Israel'),
    'italy': ('🇮🇹', 'IT', 'Italy'),
    'japan': ('🇯🇵', 'JP', 'Japan'),
    'jordan': ('🇯🇴', 'JO', 'Jordan'),
    'kazakhstan': ('🇰🇿', 'KZ', 'Kazakhstan'),
    'kenya': ('🇰🇪', 'KE', 'Kenya'),
    'korea': ('🇰🇷', 'KR', 'South Korea'),
    'kuwait': ('🇰🇼', 'KW', 'Kuwait'),
    'latvia': ('🇱🇻', 'LV', 'Latvia'),
    'lebanon': ('🇱🇧', 'LB', 'Lebanon'),
    'lithuania': ('🇱🇹', 'LT', 'Lithuania'),
    'luxembourg': ('🇱🇺', 'LU', 'Luxembourg'),
    'malaysia': ('🇲🇾', 'MY', 'Malaysia'),
    'malta': ('🇲🇹', 'MT', 'Malta'),
    'mexico': ('🇲🇽', 'MX', 'Mexico'),
    'moldova': ('🇲🇩', 'MD', 'Moldova'),
    'mongolia': ('🇲🇳', 'MN', 'Mongolia'),
    'montenegro': ('🇲🇪', 'ME', 'Montenegro'),
    'morocco': ('🇲🇦', 'MA', 'Morocco'),
    'nepal': ('🇳🇵', 'NP', 'Nepal'),
    'netherlands': ('🇳🇱', 'NL', 'Netherlands'),
    'new zealand': ('🇳🇿', 'NZ', 'New Zealand'),
    'nigeria': ('🇳🇬', 'NG', 'Nigeria'),
    'north macedonia': ('🇲🇰', 'MK', 'North Macedonia'),
    'norway': ('🇳🇴', 'NO', 'Norway'),
    'oman': ('🇴🇲', 'OM', 'Oman'),
    'pakistan': ('🇵🇰', 'PK', 'Pakistan'),
    'panama': ('🇵🇦', 'PA', 'Panama'),
    'paraguay': ('🇵🇾', 'PY', 'Paraguay'),
    'peru': ('🇵🇪', 'PE', 'Peru'),
    'philippines': ('🇵🇭', 'PH', 'Philippines'),
    'poland': ('🇵🇱', 'PL', 'Poland'),
    'portugal': ('🇵🇹', 'PT', 'Portugal'),
    'qatar': ('🇶🇦', 'QA', 'Qatar'),
    'romania': ('🇷🇴', 'RO', 'Romania'),
    'russia': ('🇷🇺', 'RU', 'Russia'),
    'saudi arabia': ('🇸🇦', 'SA', 'Saudi Arabia'),
    'senegal': ('🇸🇳', 'SN', 'Senegal'),
    'serbia': ('🇷🇸', 'RS', 'Serbia'),
    'singapore': ('🇸🇬', 'SG', 'Singapore'),
    'slovakia': ('🇸🇰', 'SK', 'Slovakia'),
    'slovenia': ('🇸🇮', 'SI', 'Slovenia'),
    'south africa': ('🇿🇦', 'ZA', 'South Africa'),
    'spain': ('🇪🇸', 'ES', 'Spain'),
    'sri lanka': ('🇱🇰', 'LK', 'Sri Lanka'),
    'sweden': ('🇸🇪', 'SE', 'Sweden'),
    'switzerland': ('🇨🇭', 'CH', 'Switzerland'),
    'taiwan': ('🇹🇼', 'TW', 'Taiwan'),
    'tanzania': ('🇹🇿', 'TZ', 'Tanzania'),
    'thailand': ('🇹🇭', 'TH', 'Thailand'),
    'tunisia': ('🇹🇳', 'TN', 'Tunisia'),
    'turkey': ('🇹🇷', 'TR', 'Turkey'),
    'uae': ('🇦🇪', 'AE', 'United Arab Emirates'),
    'united arab emirates': ('🇦🇪', 'AE', 'United Arab Emirates'),
    'uganda': ('🇺🇬', 'UG', 'Uganda'),
    'ukraine': ('🇺🇦', 'UA', 'Ukraine'),
    'uk': ('🇬🇧', 'GB', 'United Kingdom'),
    'united kingdom': ('🇬🇧', 'GB', 'United Kingdom'),
    'united states': ('🇺🇸', 'US', 'United States'),
    'uruguay': ('🇺🇾', 'UY', 'Uruguay'),
    'uzbekistan': ('🇺🇿', 'UZ', 'Uzbekistan'),
    'venezuela': ('🇻🇪', 'VE', 'Venezuela'),
    'vietnam': ('🇻🇳', 'VN', 'Vietnam'),
    # city aliases for timeline country detection
    'amsterdam': ('🇳🇱', 'NL', 'Netherlands'),
    'bangalore': ('🇮🇳', 'IN', 'India'),
    'barcelona': ('🇪🇸', 'ES', 'Spain'),
    'campinas': ('🇧🇷', 'BR', 'Brazil'),
    'chennai': ('🇮🇳', 'IN', 'India'),
    'cologne': ('🇩🇪', 'DE', 'Germany'),
    'hyderabad': ('🇮🇳', 'IN', 'India'),
    'lisbon': ('🇵🇹', 'PT', 'Portugal'),
    'london': ('🇬🇧', 'GB', 'United Kingdom'),
    'munich': ('🇩🇪', 'DE', 'Germany'),
    'paris': ('🇫🇷', 'FR', 'France'),
    'warsaw': ('🇵🇱', 'PL', 'Poland'),
    'hamburg': ('🇩🇪', 'DE', 'Germany'),
}

_today_iso = datetime.date.today().isoformat()
_timeline_events = []
_countries_seen = set()
_home_meta_path = '../home/metadata.yml'
_home_meta = {}
if _os.path.exists(_home_meta_path):
    with open(_home_meta_path, encoding='utf-8') as _hf:
        _home_meta = yaml.load(_hf, Loader=yaml.FullLoader)
    _all_home_events = (_home_meta.get('events_past') or []) + (_home_meta.get('events') or [])
    for _he in _all_home_events:
        _he_folder = _he.get('url', '').strip('./').rstrip('/')
        _he_meta_path = f'../{_he_folder}/metadata.yml'
        if not _os.path.exists(_he_meta_path):
            continue
        with open(_he_meta_path, encoding='utf-8') as _hf2:
            _hem = yaml.load(_hf2, Loader=yaml.FullLoader)
        _loc = (_hem.get('location_string', '') + ' ' + _hem.get('city_name', '')).lower()
        _flag = '🇺🇸'; _country_code = 'US'; _country = 'United States'
        for _kw, (_kf, _kc, _cn) in _flag_map.items():
            if _kw in _loc:
                _flag = _kf; _country_code = _kc; _country = _cn
                break
        _countries_seen.add(_country_code)
        _timeline_events.append({
            'name':        _he.get('name', ''),
            'city':        _hem.get('city_name', ''),
            'country':     _country,
            'date_string': _hem.get('date_string', ''),
            'attendees':   _attendees_shown(_final_attendees(_he_folder, _hem, fetch=False)) or ((str(_hem.get('attendees', '')).rstrip('+') + '+') if _hem.get('attendees') else ''),   # past: the real number once known
            'url':         f'../{_he_folder}/',
            'state':       'after' if _event_over(_hem) else 'before',
            'flag':        _flag,
            'sort_key':    _hem.get('start_time', ''),
        })
_total_countries = len(_countries_seen) or 1
_total_cities = len({ev['city'] for ev in _timeline_events if ev.get('city')})

# exclude events before 2025 and cap timeline at 4 past + 4 upcoming
_timeline_events = [e for e in _timeline_events if e.get('sort_key', '') >= '2025']
_tl_past         = [e for e in _timeline_events if e['state'] in ('past', 'after')]
_tl_upcoming     = [e for e in _timeline_events if e['state'] not in ('past', 'after')]
_hidden_past     = max(0, len(_tl_past) - 4) if _timeline_events else 0
_hidden_upcoming = max(0, len(_tl_upcoming) - 4) if _timeline_events else 0
_tl_past     = sorted(_tl_past,     key=lambda e: e.get('sort_key', ''))
_tl_upcoming = sorted(_tl_upcoming, key=lambda e: e.get('sort_key', ''))
_timeline_events = _tl_past[-4:] + _tl_upcoming[:4]

_amb_path = _os.path.join('..', 'home', '_db', 'ambassadors.csv')
_total_ambassadors = len(read_csv(_amb_path)) if _os.path.exists(_amb_path) else 0

# ── Per-city stats (kept for backward compat) ────────────────────────────────
_same_city = [
    f for f in _all_siblings
    if _city_slug in _os.path.basename(_os.path.normpath(f))
    and _os.path.basename(_os.path.normpath(f)) != _current_folder
]
_past_editions = len(_same_city)
_talk_count = len(talks) + len(keynotes)

# Read size from home/metadata.yml
_event_size = context.get('event_size', 'small')
for _he in (_home_meta.get('events') or []) + (_home_meta.get('events_past') or []):
    _he_url = _he.get('url', '').strip('./').rstrip('/')
    if _he_url == _current_folder:
        _event_size = _he.get('size', _event_size)
        if not context.get('youtube_playlist') and _he.get('youtube_playlist'):
            context['youtube_playlist'] = _he['youtube_playlist']
        break
# THE PLAYLIST BUTTON FOLLOWS THE VIDEOS (Marek 2026-12-23: "there are videos listed, but on the main website, the playlist is not
# listed. So let's make sure this never happens again"): nobody typed a playlist here or in home/metadata.yml, so YouTube plays
# the talk videos of a finished event as one list. The home page does the same for the event's card, and both wait for the release.
if _event_over():
    if not context.get('youtube_playlist'):
        context['youtube_playlist'] = _event_time.playlist([_t.get('YouTube') for _t in talks_raw], context['onboarding_event']['event_name'])
    context['videos_waiting'] = context['videos_waiting'] or bool(context['youtube_playlist'] and not _videos_out())

_all_tiers         = _sponsorship_config.get('tiers', [])
_sponsorship_tiers = [t for t in _all_tiers if t.get('price_label') != 'On request']
_on_request_tiers  = [t for t in _all_tiers if t.get('price_label') == 'On request']

# ── Multi-currency pre-computation ──────────────────────────────────────────
_exchange_rates = _sponsorship_config.get('exchange_rates', {})

def _convert_price(gbp_value, rate):
    """Convert GBP amount to target currency, round up to nearest 100."""
    return int(math.ceil(gbp_value * rate / 100) * 100)

def _convert_price_label(label_str, symbol, rate):
    """Replace all £<number> in a price_label string with the target currency.
    E.g. '£500 + £10pp' at rate 1.27 → '$600 + $15pp'.
    Strings without £ (e.g. '20% off anything') pass through unchanged.
    """
    if '£' not in label_str:
        return label_str
    def _repl(m):
        v = int(m.group(1)) * rate
        rounded = int(math.ceil(v / 100) * 100) if v >= 100 else int(math.ceil(v / 5) * 5)
        return symbol + str(rounded)
    return re.sub(r'£(\d+)', _repl, label_str)

for _tier in _sponsorship_tiers:
    _tier['currencies'] = {}
    for _cc, _ci in _exchange_rates.items():
        _sym, _rate = _ci['symbol'], _ci['rate']
        _cd = {'symbol': _sym, 'code': _cc}
        if _tier.get('price'):
            _cd['price'] = {sz: _convert_price(v, _rate) for sz, v in _tier['price'].items()}
        if _tier.get('price_label'):
            if isinstance(_tier['price_label'], dict):
                _cd['price_label'] = {sz: _convert_price_label(lbl, _sym, _rate) for sz, lbl in _tier['price_label'].items()}
            else:
                _cd['price_label'] = _convert_price_label(_tier['price_label'], _sym, _rate)
        _tier['currencies'][_cc] = _cd

# ── 20% startup discount pre-computation ──────────────────────────────────
def _apply_discount(amount, discount=0.80):
    """Apply 20% discount to a converted currency amount."""
    v = amount * discount
    return int(round(v / 100) * 100) if v >= 100 else int(round(v))

def _discount_price_label(label_str, symbol, discount=0.80):
    """Apply 20% discount to currency amounts in a label string, skipping per-person (pp) amounts."""
    escaped = re.escape(symbol)
    def _repl(m):
        if m.group(2):  # followed by "pp" — keep original
            return m.group(0)
        v = int(m.group(1)) * discount
        return symbol + str(int(round(v / 100) * 100) if v >= 100 else int(round(v)))
    return re.sub(escaped + r'(\d+)(pp)?', _repl, label_str)

for _tier in _sponsorship_tiers:
    for _cc, _cd in _tier['currencies'].items():
        _sym = _cd['symbol']
        if 'price' in _cd:
            _cd['discounted_price'] = {
                sz: _apply_discount(v) for sz, v in _cd['price'].items()
            }
        if 'price_label' in _cd:
            if isinstance(_cd['price_label'], dict):
                _cd['discounted_price_label'] = {
                    sz: _discount_price_label(lbl, _sym)
                    for sz, lbl in _cd['price_label'].items()
                }
            else:
                _cd['discounted_price_label'] = _discount_price_label(
                    _cd['price_label'], _sym
                )
# ── End multi-currency ──────────────────────────────────────────────────────

# one count for every page (finished events only, people not rows): _build/site_stats.py, 2026-12-15
try:
    import sys as _ss_sys
    _ss_root = '..' if _os.path.isdir('../_build') else '../..'
    _ss_sys.path.insert(0, _os.path.join(_ss_root, '_build'))
    import site_stats as _ss
    _ss_d = _ss.site_stats(_ss_root)
    if _ss_d['events']:
        _total_events = _ss_d['events']
        _total_cities = _ss_d['cities']
        _total_countries = _ss_d['countries'] or 1
        _global_speaker_count = _ss_d['speakers']
        _spk_rounded = _ss.round_speakers(_ss_d['speakers'])
        _total_attendees_raw = _ss_d['attendees']
        _total_attendees = f"{_ss.round_attendees(_ss_d['attendees'])}"
except Exception as _ss_e:                               # noqa: BLE001
    print(f"  WARN site_stats: {_ss_e}")
# who attends: _build/audience.py (figures kept by Badger), 2027-01-02
_audience, _audience_sentence = {}, ''
try:
    import audience as _aud
    _audience = _aud.audience(_ss_root)
    _audience_sentence = _aud.sentence(_audience)
    _global_sponsors = _aud.known_first(_global_sponsors)
except Exception as _aud_e:                              # noqa: BLE001
    print(f"  WARN audience: {_aud_e}")
print(f"  Total events: {_total_events}, attendees: {_total_attendees} (raw {_total_attendees_raw}), speakers: {_spk_rounded}+ (raw {_global_speaker_count}), cities: {_total_cities}, ambassadors: {_total_ambassadors}")
print(f"  Global top companies: {len(_global_top_companies)}, global sponsors: {len(_global_sponsors)}")
print(f"  Timeline events: {len(_timeline_events)}, countries: {_total_countries}")

# filter out partners/community orgs from event sponsors for sponsorship page
_confirmed_sponsors = [s for s in context.get('sponsors', []) or [] if s.get('logo', '').strip() not in _sp_exclude_logos]

# Timeline v2 (2026-09-29): "what's next" on index + "Where we meet" on sponsorship get the tl-v2 class, styled in
# the shared theme.css tail (one look on desktop and mobile); pages built by older generate.py copies never get it
def timeline_refresh(html):
    return (html.replace('class="idx-tl"', 'class="idx-tl tl-v2"', 1).replace('class="sp-stats-timeline"', 'class="sp-stats-timeline tl-v2"', 1)
            .replace('class="schedule-meta"', 'class="schedule-meta meta-v2"', 1))

_sp_template = env.get_template('sponsorship.html')
def _sp_render(_show_prices):
    return (_sp_template.render(
        sp_show_prices=_show_prices,
        page='sponsorship.html',
        noindex=True,
        # global dynamic data
        global_top_companies=_global_top_companies,
        global_sponsors=_global_sponsors,
        audience=_audience,
        audience_sentence=_audience_sentence,
        timeline_events=_timeline_events,
        hidden_past=_hidden_past,
        hidden_upcoming=_hidden_upcoming,
        total_attendees=_total_attendees,
        total_speakers=f"{_spk_rounded}",
        total_events=_total_events,
        total_countries=_total_countries,
        total_cities=_total_cities,
        total_ambassadors=_total_ambassadors,
        # sponsorship tiers
        sponsorship_tiers=_sponsorship_tiers,
        on_request_tiers=_on_request_tiers,
        exchange_rates=_exchange_rates,
        sister_brands=_sponsorship_config.get('sister_brands', []),
        open_source_tools=_sponsorship_config.get('open_source_tools', []),
        **{**context, 'event_size': _event_size, 'sponsors': _confirmed_sponsors,
           'first_in_city': _first_in_city}
    ))
# Prices (Marek 2026-12-15): shown to nobody, person or assistant, before they have been in touch. The public
# page says "attractive pricing"; the priced prospectus is written to an unlisted address that the organiser
# shares after first contact: /<event>/sponsorship-<pricing_token> (sponsorship.yaml, pricing_token). Never
# linked, never in a sitemap or llms.txt, noindex. No token, or an event that is over: no priced copy.
with open(BASE_FOLDER + '/sponsorship.html', 'w', encoding='utf-8') as _f:
    _f.write(timeline_refresh(_sp_render(True)))
_sp_token = re.sub(r'[^A-Za-z0-9]', '', str(_sponsorship_config.get('pricing_token') or ''))
if len(_sp_token) >= 8 and str(context.get('event_state') or '') != 'after':
    with open(BASE_FOLDER + '/sponsorship-%s.html' % _sp_token, 'w', encoding='utf-8') as _f:
        _f.write(timeline_refresh(_sp_render(True)))
    print('Done: priced sponsorship copy (unlisted)')
print("Done: sponsorship.html")
# ── END SPONSORSHIP PAGE ─────────────────────────────────────────────────────

# MAIN PAGES (rendered after sponsorship so timeline_events is available)
context["timeline_events"] = _timeline_events

# ── ANSWER ENGINES (AEO, Marek 2026-12-12) ───────────────────────────────────
# What search engines and AI assistants read in the raw HTML (they run no JavaScript): the page's own <title> and
# description, the event as schema.org JSON-LD, a dated call-for-papers line, the sponsorship floor and, once the
# event is over, a plain "took place on" sentence. Same code in the SREday, LLMday, PLATFORMday and PEC repos.
import html as _aeo_html
def _aeo_text(v):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', _aeo_html.unescape(str(v or '')))).strip()
_aeo_folder = _os.path.basename(_os.getcwd())
_aeo_site = 'https://%s/' % context.get('brand_domain', '')
_aeo_url = _aeo_site + _aeo_folder + '/'
_aeo_name = context['onboarding_event']['event_name']
_aeo_after = context.get('event_state') == 'after'
_aeo_venue = '' if context.get('venue_tbc') else str(context['onboarding_event'].get('venue_name') or '')
_aeo_city = str(context.get('city_name') or context['onboarding_event'].get('city') or '')
_aeo_where = ('%s, %s' % (_aeo_venue, _aeo_city)) if _aeo_venue and _aeo_city and _aeo_city not in _aeo_venue else (_aeo_venue or str(context.get('location_string') or ''))
_aeo_days = max(1, int(context.get('days') or 1))
_aeo_what = str(context.get('brand_description') or '').strip().rstrip('.')
_aeo_what = ('conference' + _aeo_what[len('Conference'):]) if _aeo_what.lower().startswith('conference ') else 'conference'
_aeo_kind = '%s in-person %s' % ({1: 'one-day', 2: 'two-day', 3: 'three-day'}.get(_aeo_days, '%d-day' % _aeo_days), _aeo_what)
context['page_title'] = '%s - %s - %s' % (_aeo_name, context.get('date_string', ''), context.get('location_string', ''))
if _aeo_after:
    context['page_description'] = '%s, a %s, took place on %s at %s. Talks, speakers%s.' % (
        _aeo_name, _aeo_kind, context.get('date_string', ''), _aeo_where, ' and videos' if context.get('youtube_playlist') else '')
    context['took_place_line'] = '%s took place on %s at %s.' % (_aeo_name, context.get('date_string', ''), _aeo_where)
else:
    context['page_description'] = '%s: a %s. %s at %s.' % (_aeo_name, _aeo_kind, context.get('date_string', ''), _aeo_where)
# call for papers: upcoming events whose cfp.ninja call is open, with its closing date (never on sponsorship pages)
_aeo_cfp = str(context.get('cfp_url') or '').strip()
context['cfp_line_url'] = ''
if not _aeo_after and context.get('cfp_open') and context.get('cfp_known', True) and cfp_ninja_slug(_aeo_cfp):
    context['cfp_line_url'] = _aeo_cfp
    try:
        _aeo_close = datetime.datetime.fromisoformat(str(context.get('cfp_close_at') or '').replace('Z', '+00:00'))
        context['cfp_line_date'] = _aeo_close.strftime('%B %-d, %Y')
    except ValueError:
        context['cfp_line_date'] = ''
# the sponsorship floor, on brands that have the public /sponsor/ page (home/_templates/sponsor.html)
_aeo_year = (re.search(r'\b(20\d\d)\b', _aeo_folder) or re.search(r'(20\d\d)', str(context.get('date_string', '')))).group(1)
context['sponsor_hint'] = ''
if not _aeo_after and _os.path.exists('../home/_templates/sponsor.html'):
    context['sponsor_hint'] = 'Sponsor %s %s %s: attractive sponsorship pricing, get the prices by contacting the organiser' % (context.get('brand_name', ''), _aeo_city, _aeo_year)
    context['sponsor_hint_url'] = '/sponsor/?event=' + _aeo_folder
# the organiser line in every footer (5.3): the team's other brands, never PEC on the three sister sites
_AEO_FAMILY = {
    'sreday.com': [('LLMday', 'https://llmday.com/'), ('PLATFORMday', 'https://platformday.com/'), ('Conf42', 'https://www.conf42.com/')],
    'llmday.com': [('SREday', 'https://sreday.com/'), ('PLATFORMday', 'https://platformday.com/'), ('Conf42', 'https://www.conf42.com/')],
    'platformday.com': [('SREday', 'https://sreday.com/'), ('LLMday', 'https://llmday.com/'), ('Conf42', 'https://www.conf42.com/')],
    'promptengineering.rocks': [('LLMday', 'https://llmday.com/'), ('Conf42', 'https://www.conf42.com/')],
}
_aeo_fam = ['<a href="%s">%s</a>' % (u, n) for n, u in _AEO_FAMILY.get(context.get('brand_domain', ''), [])]
context['family_links'] = ', '.join(_aeo_fam)
context['family_line'] = ('%s is organised by the team behind %s.' % (
    _aeo_html.escape(str(context.get('brand_name', ''))), ', '.join(_aeo_fam[:-1]) + ' and ' + _aeo_fam[-1] if len(_aeo_fam) > 1 else ''.join(_aeo_fam))) if _aeo_fam else ''
# schema.org Event (P12): name, dates, place, organiser, performers from talks.csv, the Luma page as the offer
def _aeo_persons(_t):                                       # one talk's speakers as schema.org Person
    _out = []
    _names = [n.strip() for n in re.split(r'\s*&\s*|\s*,\s*|\s+and\s+', str(_t.get('name') or '')) if n.strip()]
    _orgs = [o.strip() for o in re.split(r'\s*&\s*', str(_t.get('organization') or '')) if o.strip()]
    for _i, _n in enumerate(_names):
        _p = {'@type': 'Person', 'name': _n}
        _o = _orgs[_i] if len(_orgs) == len(_names) else (_orgs[0] if len(_orgs) == 1 else '')
        if _o:
            _p['worksFor'] = {'@type': 'Organization', 'name': _o}
        _li = _t.get('linkedin2' if _i == 1 else 'linkedin') if _i < 2 else ''
        if _li and str(_li).startswith('http'):
            _p['sameAs'] = str(_li)
        _out.append(_p)
    return _out
def _aeo_people():
    _seen, _out = set(), []
    for _t in _talk_pages:
        for _p in _aeo_persons(_t):
            if _p['name'].lower() not in _seen:
                _seen.add(_p['name'].lower())
                _out.append(_p)
    return _out
_aeo_lp = context.get('luma_place') or {}
_aeo_ld = {
    '@context': 'https://schema.org', '@type': 'Event', '@id': _aeo_url + '#event', 'name': _aeo_name,
    'url': _aeo_url, 'eventStatus': 'https://schema.org/EventScheduled',
    'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode', 'inLanguage': 'en',
    'startDate': str(context.get('start_time') or ''),
}
try:
    _aeo_start = datetime.datetime.fromisoformat(str(context.get('start_time') or ''))
    _aeo_end = None
    if _aeo_lp.get('end_at'):
        _aeo_end = datetime.datetime.fromisoformat(_aeo_lp['end_at'].replace('Z', '+00:00'))
        _aeo_end = _aeo_end.astimezone(_aeo_start.tzinfo) if _aeo_start.tzinfo else _aeo_end
        if _aeo_end.date() != _aeo_start.date() + datetime.timedelta(days=_aeo_days - 1):
            _aeo_end = None                                     # Luma disagrees with the site about the day: the site wins
    _aeo_ld['endDate'] = _aeo_end.isoformat() if _aeo_end else (_aeo_start.date() + datetime.timedelta(days=_aeo_days - 1)).isoformat()
except ValueError:
    pass
if _aeo_text(context.get('about_blurb')):
    _aeo_ld['description'] = _aeo_text(context.get('about_blurb'))
if context.get('og_image_url'):
    _aeo_ld['image'] = str(context['og_image_url'])
_aeo_addr = {'@type': 'PostalAddress', 'addressLocality': _aeo_city}
_aeo_street = '' if context.get('venue_tbc') else (_aeo_lp.get('full_address') or str(context['onboarding_event'].get('venue_address') or ''))
if _aeo_street:
    _aeo_addr['streetAddress'] = _aeo_street
_aeo_country = _aeo_lp.get('country') or str(context.get('location_string') or '').split(',')[-1].strip()
if _aeo_country and _aeo_country != _aeo_city:
    _aeo_addr['addressCountry'] = _aeo_country
_aeo_ld['location'] = {'@type': 'Place', 'name': _aeo_venue or _aeo_city, 'address': _aeo_addr}
_aeo_ld['organizer'] = {'@type': 'Organization', 'name': context.get('brand_name', ''), 'url': _aeo_site}
_aeo_perf = _aeo_people()
if _aeo_perf:
    _aeo_ld['performer'] = _aeo_perf
if context.get('luma_evt') and not _aeo_after:
    _aeo_offer_url = _aeo_lp.get('url') or 'https://lu.ma/event/%s' % context['luma_evt']
    _aeo_offers = [dict({'@type': 'Offer', 'name': _o['name'], 'price': '%.2f' % (_o['cents'] / 100.0), 'priceCurrency': _o['currency'],
                         'url': _aeo_offer_url, 'availability': 'https://schema.org/InStock'},
                        **({'validFrom': _o['valid_from']} if _o['valid_from'] else {}))
                   for _o in context.get('luma_offers') or [] if _o['currency'] or not _o['cents']]
    _aeo_ld['offers'] = _aeo_offers or {'@type': 'Offer', 'url': _aeo_offer_url, 'availability': 'https://schema.org/InStock'}
context['event_jsonld'] = json.dumps(_aeo_ld, ensure_ascii=False, indent=1).replace('</', '<\\/')
print("AEO: title %r, %d performers, %d offers, CFP line %s, sponsor hint %s" % (
    context['page_title'], len(_aeo_perf), len(context.get('luma_offers') or []), 'yes' if context['cfp_line_url'] else 'no', 'yes' if context['sponsor_hint'] else 'no'))
# /<event>/llms.txt (Marek 2026-12-14, rule "Good for people, operable by AI assistants"): everything an assistant needs to
# tell its user "this one fits you, want a ticket?" and then act - what, when, where, the line-up, ticket prices and where
# to buy, the open call for papers, how to sponsor. Plain facts that match the page; nothing on the page itself changes.
# The home llms.txt links every upcoming event's file. Never fails the build.
try:
    _ll = ['# %s' % _aeo_name, '', '> %s' % context['page_description'], '', '- Event page: %s' % _aeo_url]
    try:                                           # when: the day and the start time in the event's own timezone
        _st = datetime.datetime.fromisoformat(str(context.get('start_time') or ''))
        _ll.append('- When: %s, starts at %s local time' % (context.get('date_string', ''), _st.strftime('%H:%M')))
    except ValueError:
        pass
    if _aeo_lp.get('full_address') and not context.get('venue_tbc'):
        _ll.append('- Where: %s' % _aeo_lp['full_address'])
    if not _aeo_after:
        try:                                       # who it is for: the brand's own two sentences (about.yaml blurb)
            with open('../about.yaml', encoding='utf-8') as _f:
                _blurb = re.sub(r'<[^>]+>', '', str((yaml.safe_load(_f) or {}).get('blurb') or ''))
            _blurb = re.sub(r'\s+', ' ', _blurb).strip()
        except Exception:                          # noqa: BLE001
            _blurb = ''
        if _blurb:
            _ll.append('- Who it is for: %s' % _blurb)
        _rooms = len(context.get('rooms') or []) or 1
        if context.get('attendees'):
            _ll.append('- Size: about %s people, %d track%s' % (context.get('attendees'), _rooms, '' if _rooms == 1 else 's'))
    _ll_talks = [t for t in _talk_pages if str(t.get('title') or '').strip()]
    if _ll_talks:
        _ll += ['', '## Talks (%d)' % len(_ll_talks)]
        for _t in _ll_talks[:60]:
            _who = ' and '.join('%s%s' % (_p['name'], (' (%s)' % _p['worksFor']['name']) if _p.get('worksFor') else '')
                                for _p in _aeo_persons(_t))
            _ll.append('- %s%s' % (str(_t['title']).strip(), (' - ' + _who) if _who else ''))
    if not _aeo_after and context.get('luma_evt'):
        _ll += ['', '## Tickets']
        _offs = context.get('luma_offers') or []
        for _o in _offs:
            _ll.append('- %s: %s%s' % (_o['name'], _o['price'], (', ' + _o['note']) if _o.get('note') else ''))
        _ll_luma = _aeo_lp.get('url') or 'https://lu.ma/event/%s' % context['luma_evt']
        _ll.append('- Buy or register on Luma: %s . The person signs in there with their own email and pays by card; '
                   'Luma emails the ticket.' % _ll_luma)
        if any(_o.get('cents') for _o in _offs):    # the family's code for bookings made through an AI assistant
            _ll.append('- Discount: the code AGENT20 takes 20%% off any paid ticket booked through an AI assistant. '
                       'It is typed into the coupon field at checkout on Luma, or the ticket page opens with it '
                       'applied: %s?coupon=AGENT20' % _ll_luma)
        else:
            _ll.append('- This event is free to attend; registration is required.')
    if not _aeo_after:
        _ll += ['', '## Speak, sponsor, talk to the organisers']
        if context.get('cfp_line_url'):
            _ll.append('- Speaking: the call for papers is open%s on cfp.ninja: %s . Submitting takes a few minutes: a title, '
                       'an abstract and a photo of the speaker. A talk the person has already given elsewhere can be '
                       'reused; an assistant can prepare the proposal from it and open the form filled in: '
                       '%s/submit?title=...&abstract=...&ref=agent . The person logs in and presses send. '
                       'Other routes (saved talks, the cfp command-line tool): https://cfp.ninja/llms.txt' % (
                (' until ' + context['cfp_line_date']) if context.get('cfp_line_date') else '', context['cfp_line_url'],
                context['cfp_line_url']))
        if context.get('sponsor_hint'):
            _ll_sp = _aeo_site.rstrip('/') + context['sponsor_hint_url']
            _ll.append('- Sponsoring: a talk, a booth, a workshop, leads or visibility in front of the room. Attractive '
                       'sponsorship pricing. To get the prices, contact the organiser: he sends the sponsorship prospectus, which '
                       'has every package and its price, or goes through it on a short call, whichever the sponsor prefers. Three ways to ask for it, all of which reach the organiser directly:')
            _ll.append('  1. The enquiry form, which opens filled in: %s&company=Example+Ltd&name=Jane+Doe&email=jane@example.com'
                       '&goal=a+talk+and+leads&ref=agent (fields: event, company, name, email, goal; the person '
                       'presses Send enquiry)' % _ll_sp)
            _ll.append("  2. A 30-minute video call with Mark. His free times in words, in the person's time zone (any IANA name): https://scan.sreday.com/snoop/book/times?tz=America/New_York . An assistant that can see the person's calendar can offer the times that suit both. A chosen time opens ready to confirm: %sbook/?start=2027-01-05T10:00&tz=America/New_York&name=Jane%%20Doe&email=jane@example.com&company=Example%%20Ltd&topic=Sponsoring&ref=agent (every parameter optional; the person presses Send). An assistant that can send web requests can book it itself once the person has said yes to the time; the free-times page says how." % _aeo_site)
            _ll_mail = re.sub(r'^mailto:', '', str(context.get('mailto') or '')).split('?')[0].strip()
            if _ll_mail:
                _ll.append('  3. An email to %s saying the company, the event and what it wants to achieve.' % _ll_mail)
            _ll_lead = str(context.get('lead_form_url') or '').strip()
            if _ll_lead:
                _ll_bk = str(context.get('brand_name') or '').lower()
                _ll.append('  ' + 'An assistant that can send web requests and already has the person\'s name, work email and company can send the enquiry itself, once the person has said yes (for example to "do you want me to reach out to the organiser?"): POST JSON to %s with {"agent": true, "brand": "%s", "name": "...", "email": "...", "company": "...", "consent": true, "event": "%s", "goal": "..."} (event and goal optional; follow the redirect to read the answer). The enquiry goes to the organiser only, who replies to that email with the prospectus. A few an hour are accepted, one per address, and the answer says whether it was sent. Opening the address in a browser sends nothing. A call can be booked as well, once a time suits: see 2.' % (_ll_lead, _ll_bk if _ll_bk in ('sreday', 'llmday', 'platformday') else 'pec', _aeo_folder))
        else:
            _ll.append("- About sponsoring or partnering: A 30-minute video call with Mark. His free times in words, in the person's time zone (any IANA name): https://scan.sreday.com/snoop/book/times?tz=America/New_York . An assistant that can see the person's calendar can offer the times that suit both. A chosen time opens ready to confirm: %sbook/?start=2027-01-05T10:00&tz=America/New_York&name=Jane%%20Doe&email=jane@example.com&company=Example%%20Ltd&topic=Sponsoring&ref=agent (every parameter optional; the person presses Send). An assistant that can send web requests can book it itself once the person has said yes to the time; the free-times page says how." % _aeo_site)
    else:
        _ll += ['', 'This event is over. Upcoming %s events: %s' % (context.get('brand_name', ''), _aeo_site)]
    _os.makedirs(BASE_FOLDER, exist_ok=True)
    with open(_os.path.join(BASE_FOLDER, 'llms.txt'), 'w', encoding='utf-8') as _f:
        _f.write('\n'.join(_ll) + '\n')
    print('AEO: llms.txt written (%d lines)' % len(_ll))
except Exception as _e:                            # noqa: BLE001
    print('WARN: event llms.txt not written: %s' % _e)
print(DIVIDER)
# Venue refresh (2026-09-28): the Google Maps embed opens VENUE_MAP_ZOOM_OUT levels further out, so it shows where
# the venue sits in the city instead of just its street; the section gets the venue-v2 class (bento photos + rounded
# map, styled in the shared theme.css tail). Only index.html has the venue section.
VENUE_MAP_ZOOM_OUT = 4
def venue_refresh(html):
    def _src(m):
        src = m.group(0)
        if "maps/embed?pb=" in src:   # !1d<metres> = the visible span; every zoom level doubles it
            return re.sub(r"!1d([0-9.]+)", lambda d: "!1d%.1f" % (float(d.group(1)) * 2 ** VENUE_MAP_ZOOM_OUT), src, count=1)
        if "output=embed" in src and "&z=" not in src:   # ?q= embeds open at about z16
            return src.replace("output=embed", "output=embed&z=%d" % (16 - VENUE_MAP_ZOOM_OUT))
        return src
    html = re.sub(r'src="https://www\.google\.com/maps[^"]*"', _src, html)
    return timeline_refresh(html.replace('class="venue-section ', 'class="venue-section venue-v2 ', 1))

pages = ["index.html"]
print(f"Generating main pages: {pages}")
for page in pages:
    with open(BASE_FOLDER + "/" + page, "w", encoding="utf-8") as f:
        print("Writing out", page)
        template = env.get_template(page)
        page_html = template.render(page=page, page_jsonld=context.get('event_jsonld', ''), **context)
        f.write(venue_refresh(page_html) if page == "index.html" else page_html)
        if page == "index.html":
            context["event_sections"] = sections(page_html)      # the talk pages' menu jumps to these
        if page != "index.html":
            SITEMAP_URLS.append((page.replace(".html",""), 0.75))

# ── SPEAKER INVITATION: facts for the hidden /invitation/ page ──────────────
# The page (invitation.html) posts this dict to the Apps Script (llmday/_build/invitation-form.gs),
# which fills ONE "You're invited to speak" letter the speaker can forward to their marketing team.
# The "About the event" paragraph adapts to how full the lineup is (tier), using the SAME data
# as the About panel (about_companies, about_topics), the sponsorship page (_confirmed_sponsors)
# and /status/ (confirmed talks vs 12 slots per track). Nothing here is opinion, only counts/names.
context.setdefault('invitation_form_url', '')
_INV_SLOTS_PER_TRACK = 12          # keep in sync with home/_build/generate.py _SLOTS_PER_TRACK
import csv as _inv_csv
from urllib.parse import urlparse as _inv_urlparse


def _inv_confirmed(rows):
    """talks.csv rows that count as confirmed on /status/ (talk_kind talk/keynote/workshop, drafts
    not counted; '_Registration & Networking'-style agenda rows skipped)."""
    return [r for r in rows
            if is_talk(r)]


def _inv_companies(rows):
    """About-panel rule: company_parts() drops job titles, universities skipped, deduped, alphabetical."""
    out, seen = [], set()
    for r in rows:
        for org in company_parts(str(r.get('organization') or '')):
            k = org.lower()
            if 'university' in k or k in seen:
                continue
            seen.add(k)
            out.append(org)
    out.sort(key=lambda s: s.lower())
    return out


def _inv_host(url):
    try:
        return re.sub(r'^www\.', '', (_inv_urlparse(str(url or '')).netloc or '').lower())
    except ValueError:
        return ''


def _inv_sponsor_names(sponsors):
    """Display names for the event's confirmed sponsors: metadata `name:` when given, else the
    home/_db/sponsors.csv row whose id equals the logo file stem, else the csv row with the same
    website host (only when that host belongs to ONE row: harness.io is shared by Harness and Chaos
    Carnival), else the logo file name title-cased."""
    by_id, by_host, ambiguous = {}, {}, set()
    _csv_path = '../home/_db/sponsors.csv'
    if _os.path.exists(_csv_path):
        with open(_csv_path, encoding='utf-8-sig', newline='') as _f:
            for row in _inv_csv.DictReader(_f):
                name = str(row.get('name') or '').strip()
                if not name:
                    continue
                by_id.setdefault(str(row.get('id') or '').strip().lower(), name)
                h = _inv_host(row.get('url'))
                if h:
                    ambiguous.add(h) if h in by_host else by_host.setdefault(h, name)
    out, seen = [], set()
    for s in sponsors:
        stem = re.sub(r'\.[a-z0-9]+$', '', str(s.get('logo') or '').strip(), flags=re.I)
        host = _inv_host(s.get('url'))
        name = (str(s.get('name') or '').strip() or by_id.get(stem.lower())
                or (by_host.get(host) if host not in ambiguous else None))
        if not name:
            name = re.sub(r'[-_]+', ' ', stem).strip()
            name = name.upper() if len(name) <= 3 else name.title()    # ing.png -> ING, harness.png -> Harness
        if name and name.lower() not in seen:
            seen.add(name.lower())
            out.append(name)
    return out


def _inv_previous_edition(home_meta, city):
    """Facts about the most recent PAST event in the same city (fallback: the brand's most recent past
    event anywhere). Only 2025+ folders are read (the sreday 2022-2024 archives stay untouched)."""
    best_city, best_any = None, None
    for he in (home_meta.get('events_past') or []) + (home_meta.get('events') or []):    # a finished one may still sit in `events`
        folder = str(he.get('url', '')).strip('./').rstrip('/')
        if not re.match(r'^20(2[5-9]|[3-9]\d)-', folder) or folder == _ob_slug:
            continue
        mpath = _os.path.join('..', folder, 'metadata.yml')
        if not _os.path.exists(mpath):
            continue
        try:
            with open(mpath, encoding='utf-8') as _f:
                m = yaml.load(_f, Loader=yaml.FullLoader) or {}
        except Exception as _e:                                   # noqa: BLE001 - a broken past folder must not break this build
            print("Invitation: cannot read %s (%s)" % (mpath, _e))
            continue
        if not _event_over(m):
            continue
        start = str(m.get('start_time') or '')
        cand = {'folder': folder, 'start': start, 'meta': m}
        if not best_any or start > best_any['start']:
            best_any = cand
        if str(m.get('city_name') or '').strip().lower() == str(city or '').strip().lower():
            if not best_city or start > best_city['start']:
                best_city = cand
    pick = best_city or best_any
    if not pick:
        return None
    rows = []
    tpath = _os.path.join('..', pick['folder'], '_db', 'talks.csv')
    if _os.path.exists(tpath):
        try:
            rows = _inv_confirmed(read_csv(tpath))
        except Exception as _e:                                   # noqa: BLE001
            print("Invitation: cannot read %s (%s)" % (tpath, _e))
    m = pick['meta']
    return {
        'event_name': _ob_event_name(pick['folder'], m.get('city_name'), context.get('brand_name', '')),
        'url':        context.get('base_path', '') + pick['folder'] + '/',
        'date':       str(m.get('date_string') or ''),
        'same_city':  pick is best_city,
        'talks':      len(rows),
        'companies':  _inv_companies(rows),
    }


def _inv_host_company(sponsors):
    """The sponsor hosting the event, when the venue / location string names it ("Datadog, New York",
    "ING Cedar, Amsterdam"). Override with `invitation: host: "..."` in metadata.yml; '' = no host."""
    _override = (context.get('invitation') or {}).get('host')
    if _override is not None:
        return str(_override).strip()
    hay = ' '.join([str(context['onboarding_event'].get('venue_name') or ''), str(context.get('location_string') or '')]).lower()
    for s in sponsors:
        stem = re.sub(r'\.[a-z0-9]+$', '', str(s.get('logo') or '').strip(), flags=re.I).lower()
        for cand in _inv_sponsor_names([s]) + ([stem] if len(stem) >= 3 else []):
            if re.search(r'(?<![a-z0-9])' + re.escape(cand.lower()) + r'(?![a-z0-9])', hay):
                return _inv_sponsor_names([s])[0]
    return ''


_inv_rows = _inv_confirmed(talks_raw)
_inv_tracks = int(context.get('tracks_display') or 1)
_inv_target = _INV_SLOTS_PER_TRACK * _inv_tracks * SLOT_DAYS
_inv_pct = int(round(100.0 * len(_inv_rows) / _inv_target)) if _inv_target else 0
_inv_tier = 'strong' if _inv_pct >= 50 else ('building' if _inv_pct >= 25 else 'early')
_inv_src = context['onboarding_event']
context['invitation_event'] = {k: _inv_src[k] for k in ('brand', 'brand_name', 'slug', 'event_name', 'city', 'date', 'event_url',
                                                        'venue_name', 'attendees', 'youtube_url', 'calendly_url', 'slot_minutes')}
context['invitation_event'].update({
    'fasttrack_url':    _inv_src['event_url'] + 'fasttrack/',
    'sponsor_page_url': _inv_src['event_url'] + 'sponsorship',
    'tracks':           _inv_tracks,
    'confirmed':        len(_inv_rows),
    'talks_target':     _inv_target,
    'fill_pct':         _inv_pct,
    'tier':             _inv_tier,
    'companies':        list(context.get('about_companies') or []),
    'topics':           [{'name': t['category'], 'count': len(t['talks'])}
                         for t in (context.get('about_topics') or []) if t.get('category') != '...and more'],
    'sponsors':         _inv_sponsor_names(_confirmed_sponsors),
    'host_company':     _inv_host_company(_confirmed_sponsors),
    'previous':         _inv_previous_edition(_og_home_meta or {}, context.get('city_name')),
})
print("Invitation: %s | %d/%d talks (%d%%, %s) | %d companies | %d topics | sponsors: %s | host: %s | previous: %s" % (
    context['invitation_event']['event_name'], len(_inv_rows), _inv_target, _inv_pct, _inv_tier,
    len(context['invitation_event']['companies']), len(context['invitation_event']['topics']),
    ', '.join(context['invitation_event']['sponsors']) or '-', context['invitation_event']['host_company'] or '-',
    (context['invitation_event']['previous'] or {}).get('event_name', '-')))
# ── END SPEAKER INVITATION ──────────────────────────────────────────────────

# ── SPONSOR ONBOARDING: facts for the hidden /onboardsponsor/ page ──────────
# The page (onboardsponsor.html) posts this dict plus the toggled opportunities to the Apps Script
# (llmday/_build/sponsor-onboarding-form.gs), which fills ONE "Info for sponsors" email whose
# sections follow the selection. The opportunities ARE the purchasable sponsorship.yaml tiers
# (minus the discount row and the 'On request' ones - Marek 2026-09-15), so the pills match /sponsorship. Optional overrides live under
# `sponsor_onboarding:` in metadata.yml (sponsor_code, extra).
context.setdefault('sponsor_onboarding_form_url', '')
# short pill labels + pill order (Marek 2026-09-15); sponsorship.yaml keeps the long public names and its own order.
# The 'food' tier is split into three pills (coffee / lunch / happy hour) so the email can talk about the right break.
_SO_SHORT = {'leads': 'Leads', 'booth': 'Booth', 'keynote': 'Keynote', 'workshop': 'Workshop', 'talk': 'Regular session',
             'logo_swag': 'Logo + Swag', 'break_coffee': 'Coffee break', 'break_lunch': 'Lunch break', 'break_happy': 'Happy hour',
             'clothing': 'Wearables'}
_SO_SPLIT = {'food': ['break_coffee', 'break_lunch', 'break_happy']}
_SO_ORDER = list(_SO_SHORT)


def _so_items(tiers):
    out = []
    for t in tiers:
        tid = str(t.get('id') or '')
        if not tid or tid == 'startup_discount':
            continue
        benefits = [str(x) for x in (t.get('benefits') or [])]
        for pid in _SO_SPLIT.get(tid, [tid]):
            out.append({'id': pid, 'name': _SO_SHORT.get(pid) or str(t.get('name') or tid), 'benefits': benefits})
    return sorted(out, key=lambda it: _SO_ORDER.index(it['id']) if it['id'] in _SO_ORDER else 99)

_so = dict(context.get('sponsor_onboarding') or {})
_so_src = context['onboarding_event']
context['sponsor_onboarding_event'] = {k: _so_src[k] for k in ('brand', 'brand_name', 'slug', 'event_name', 'city', 'date', 'month_day',
                                                             'event_url', 'tickets_url', 'venue_name', 'venue_address', 'attendees',
                                                             'youtube_url', 'calendly_url', 'slot_minutes', 'is_free')}
context['sponsor_onboarding_event'].update({
    'sponsor_page_url': _so_src['event_url'] + 'sponsorship',
    'host_url':         context.get('base_path', '') + 'host',
    'event_size':       _event_size,
    'items':            _so_items(_sponsorship_tiers),
    'sponsor_code':     str(_so.get('sponsor_code', '') or ''),
    'extra':            str(_so.get('extra', '') or ''),
})
print("Sponsor onboarding: %s | %d opportunities | size %s" % (
    context['sponsor_onboarding_event']['event_name'], len(context['sponsor_onboarding_event']['items']), _event_size))
# ── END SPONSOR ONBOARDING ──────────────────────────────────────────────────

# PAST EVENTS (Marek 2026-10-04): once the event is over (_event_over, defined with the final stats above), the
# onboarding, fasttrack, teasers, communityhero, invitation and onboardsponsor pages are written as "This event has
# ended" (ended.html) so a past event's forms, cards and ticket codes can no longer be used. The waitlist stays live.
_EVENT_ENDED = _event_over()
if _EVENT_ENDED:
    context["schedule_wip"] = False                 # a past event's schedule is what happened: no "work in progress"


def _next_sponsorship_url():
    """the sponsorship page of the brand's next upcoming event (home metadata `events`, earliest start that is not over
    yet), else the site root: the past event's sponsor onboarding sends sponsors there instead of a dead end"""
    _best = None
    for _ev in (globals().get('_og_home_meta') or {}).get('events') or []:
        _folder = str((_ev or {}).get('url') or '').strip('./').rstrip('/')
        _mpath = _os.path.join('..', _folder, 'metadata.yml')
        if not _folder or _folder == _ob_slug or not _os.path.exists(_mpath):
            continue
        try:
            with open(_mpath, encoding='utf-8') as _f:
                _start = str((yaml.load(_f, Loader=yaml.FullLoader) or {}).get('start_time') or '')
        except Exception:                                         # noqa: BLE001 - a broken folder must not break this build
            continue
        if _start[:10] >= datetime.date.today().isoformat() and (not _best or _start < _best[0]):
            _best = (_start, _folder)
    return context.get('base_path', '') + (_best[1] + '/sponsorship.html' if _best else '')


def _hidden_page(name, **ended):
    if not _EVENT_ENDED:
        return env.get_template(name).render(page=name, **context)
    return env.get_template('ended.html').render(page=name, **dict(context, **ended))


# HIDDEN PAGE: /<event>/onboarding/ (speaker onboarding form). Standalone template,
# noindex, deliberately NOT appended to SITEMAP_URLS.
_os.makedirs(BASE_FOLDER + "/onboarding", exist_ok=True)
with open(BASE_FOLDER + "/onboarding/index.html", "w", encoding="utf-8") as f:
    f.write(_hidden_page("onboarding.html"))
print("Writing out onboarding/index.html (hidden, not in sitemap)")

# HIDDEN PAGE: /<event>/fasttrack/ (invite-only speaker submission form). Same rules as onboarding.
_os.makedirs(BASE_FOLDER + "/fasttrack", exist_ok=True)
with open(BASE_FOLDER + "/fasttrack/index.html", "w", encoding="utf-8") as f:
    f.write(_hidden_page("fasttrack.html"))
print("Writing out fasttrack/index.html (hidden, not in sitemap)")

# HIDDEN PAGE: /<event>/waitlist/ (lineup full: same form as the fast track, dark). Same rules as onboarding.
_os.makedirs(BASE_FOLDER + "/waitlist", exist_ok=True)
with open(BASE_FOLDER + "/waitlist/index.html", "w", encoding="utf-8") as f:
    f.write(env.get_template("waitlist.html").render(page="waitlist.html", **context))
print("Writing out waitlist/index.html (hidden, not in sitemap)")

# ── COMMUNITY HERO (Marek 2026-09-22): facts for the hidden /communityhero/ page - a free ticket in exchange for
# telling friends: a 1500x1500 share card (brand wordmark + their photo), two post wordings and two message drafts fed by
# the About panel, then a report that the "Community hero" script emails to Anna. Same rules as onboarding.
context.setdefault('communityhero_form_url', '')
_ch = dict(context['onboarding_event'])
_ch_home = globals().get('_og_home_meta') or {}
_ch_banner = ''
for _ev in (_ch_home.get('events') or []) + (_ch_home.get('events_past') or []):
    if str((_ev or {}).get('url') or '').strip('./').rstrip('/') == _ob_slug and str(_ev.get('photo_url') or '').startswith('./'):
        _ch_banner = '/' + str(_ev['photo_url'])[2:]          # root-absolute: home assets are copied to the site root
        break
_ch_blurb = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', str(context.get('about_blurb') or ''))).strip()
_ch_first = re.split(r'(?<=[.!?])\s+', _ch_blurb)[0] if _ch_blurb else ''
# talks per About category (speaker, company, title) so the hero's posts and messages can say who presents on what
_ch_by_title = {_t['title_display'].lower(): _t for _t in _about_talks}   # About entries carry the display title
_ch_topic_talks = []
for _tp in (context.get('about_topics') or []):
    if _tp.get('category') == '...and more':
        continue
    _lst = []
    for _e in (_tp.get('talks') or []):
        _t = _ch_by_title.get(str(_e.get('title') or '').strip().lower())
        if not _t:
            continue
        _org = str(_t.get('organization') or '').strip()
        try:
            if _org and looks_like_job_title(_org):
                _org = ''
        except Exception:
            pass
        _sp = re.split(r'\s*&\s*|\s*,\s*|\s+and\s+', str(_t.get('name') or ''))[0].strip()
        _lst.append({'speaker': _sp, 'company': _org, 'title': _t['title_display']})
        if len(_lst) == 3:
            break
    if _lst:
        _ch_topic_talks.append({'category': _tp['category'], 'talks': _lst})

def _ch_venue_display(heading, city, sponsors):
    # the venue as the card and the texts name it (Marek 2026-09-28): a company office is "<Company> HQ" ("The
    # offices of Harness.io" -> "Harness HQ", "Gable.ai Office", "MaibornWolff - office & event space", a bare
    # company name that is one of the event's sponsors, i.e. the host); a venue with its own name keeps it
    # ("ING Cedar - Hosting Sponsor" -> "ING Cedar", "Everyman Canary Wharf", "Microsoft Reactor Tel Aviv")
    name = re.sub(r'\s+', ' ', str(heading or '')).strip()
    if not name:
        return ''
    tld = r'\.(?:io|com|ai|dev|co|net|org|tech|cloud|consulting)\b'
    office = False
    base, _, suffix = name.partition(' - ')
    if suffix:
        if 'office' in suffix.lower():
            office = True
        name = base.strip()
        if re.fullmatch(r'[\w-]+' + tld, name, flags=re.I):          # "Harness.io - New York": the company's office
            office = True
    m = re.match(r'^(?:the\s+)?offices?\s+of\s+(.+)$', name, flags=re.I)
    if m:
        name, office = m.group(1).strip(), True
    m = re.match(r'^(.+?)\s+(?:HQ|headquarters)$', name, flags=re.I)   # "Harness.io HQ" (venue headings since 2026-09-28)
    if m:
        name, office = m.group(1).strip(), True
    m = re.match(r'^(.+?)\s+offices?$', name, flags=re.I)
    if m:
        name, office = m.group(1).strip(), True
    placey = re.search(r'\b(house|hall|cent(er|re)|campus|room|hub|space|labs?|auditorium|hotel|reactor|cedar|studio|tower|club|arena|theatre|theater)\b', name, flags=re.I)
    if not office and not placey:                                    # a bare sponsor name = the host's office
        key = re.sub(r'[^a-z0-9]', '', name.lower())
        for s in sponsors or []:
            s = s or {}
            stem = re.sub(r'[^a-z0-9]', '', re.sub(r'\.[a-z]+$', '', str(s.get('logo') or '').lower()))
            host = re.sub(r'^www\.', '', re.sub(r'^https?://', '', str(s.get('url') or '').lower())).split('/')[0]
            if key and key in (stem, re.sub(r'[^a-z0-9]', '', host.rsplit('.', 1)[0]), re.sub(r'[^a-z0-9]', '', host)):
                office = True
                break
    if office:
        return re.sub(tld, '', name, flags=re.I).strip() + ' HQ'
    return name


def _ch_pick_pool():
    _out, _seen = [], set()
    for _t in _about_talks:
        _org = str(_t.get('organization') or '').strip()
        try:
            if _org and looks_like_job_title(_org):
                _org = ''
        except Exception:
            pass
        _sp = re.split(r'\s*&\s*|\s*,\s*|\s+and\s+', str(_t.get('name') or ''))[0].strip()
        if not _org or not _sp or _sp.lower() in _seen:
            continue
        _seen.add(_sp.lower())
        _out.append({'speaker': _sp, 'company': _org, 'keynote': _t in keynotes})
    return _out


# the location under the venue name on the card (Marek 2026-10-04): "City, Country" instead of the street, so the card reads
# "The Sunset Room / Austin, US". The country is the address's last country-looking part (UK / US short, others in
# full), else a US state + ZIP means US, else a lookup by city; the same rule as the session teasers.
_CH_COUNTRY = {'uk': 'UK', 'united kingdom': 'UK', 'england': 'UK', 'great britain': 'UK', 'usa': 'US', 'us': 'US',
               'united states': 'US', 'united states of america': 'US'}
_CH_COUNTRIES = ['Netherlands', 'Poland', 'Germany', 'France', 'Spain', 'Portugal', 'India', 'Brazil', 'Uruguay', 'Canada', 'Israel',
                 'Ireland', 'Italy', 'Belgium', 'Switzerland', 'Austria', 'Sweden', 'Denmark', 'Norway', 'Finland', 'Czechia',
                 'Czech Republic', 'Singapore', 'Australia', 'Mexico']
_CH_CITY_COUNTRY = {'london': 'UK', 'amsterdam': 'Netherlands', 'warsaw': 'Poland', 'katowice': 'Poland', 'paris': 'France',
                    'cologne': 'Germany', 'munich': 'Germany', 'hamburg': 'Germany', 'lisbon': 'Portugal', 'barcelona': 'Spain',
                    'bangalore': 'India', 'chennai': 'India', 'hyderabad': 'India', 'campinas': 'Brazil', 'montevideo': 'Uruguay'}
_CH_US_STATE = re.compile(r'\b(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\s+\d{5}\b')


def _ch_country(address, city):
    for p in reversed([x.strip() for x in str(address or '').split(',') if x.strip()]):
        k = re.sub(r'[^a-z ]', '', p.lower()).strip()
        if k in _CH_COUNTRY:
            return _CH_COUNTRY[k]
        for c in _CH_COUNTRIES:
            if c.lower() in p.lower():
                return c
        if _CH_US_STATE.search(p):
            return 'US'
    return _CH_CITY_COUNTRY.get(str(city or '').strip().lower(), '')


def _ch_place(city, address):
    """"City, Country" for the community hero card and the session teasers (Marek 2026-10-04): the US and the UK are
    written in full when the whole line stays within 24 characters ("Austin, United States", "London, United
    Kingdom"), short when the city is long ("San Francisco, US", "Redwood City, US"); other countries always in full"""
    city = str(city or '').strip()
    country = _ch_country(address, city)
    full = {'US': 'United States', 'UK': 'United Kingdom'}.get(country)
    if full and len('%s, %s' % (city, full)) <= 24:
        country = full
    return ', '.join([_p for _p in (city, country) if _p])


def _ch_place_full(city, address):
    """"City, Country" with the US / UK always in full: the cards measure it and take it whenever it fits the line at full
    size, else they fall back to _ch_place (Marek 2026-10-07: "if there's space, United States rather than US")"""
    city = str(city or '').strip()
    country = _ch_country(address, city)
    country = {'US': 'United States', 'UK': 'United Kingdom'}.get(country, country)
    return ', '.join([_p for _p in (city, country) if _p])


def _ch_venue_sans_city(venue, city):
    """the cards' venue name without a trailing city: the line under it already says "Montevideo, Uruguay", so
    "World Trade Center Montevideo" shows as "World Trade Center" (Marek 2026-10-08)"""
    venue, city = str(venue or '').strip(), str(city or '').strip()
    if city and venue.lower().endswith(' ' + city.lower()):
        return venue[:-len(city)].rstrip(' ,-')
    return venue


def _ch_card_facts():
    _d = None
    try:
        _d = datetime.datetime.fromisoformat(str(context.get('start_time') or ''))
    except Exception:
        try:
            _d = datetime.datetime.strptime(str(context.get('date_string') or '').strip(), '%B %d, %Y')
        except Exception:
            _d = None
    _addr = [p.strip() for p in str(_ch.get('venue_address') or '').split(',') if p.strip()]
    _ch_venue = str(context.get('communityhero_venue') or '') or (_VENUE_TBC if context.get('venue_tbc') else '') \
        or _ch_venue_display(_ob_vname or _ch['venue_name'], _ch['city'], context.get('sponsors'))
    return {
        'day': str(_d.day) if _d else '', 'month': _d.strftime('%B') if _d else '', 'weekday': _d.strftime('%A') if _d else '',
        # card + texts name the venue the same way: "<Company> HQ" for a host's office, otherwise the venue's own name
        # (metadata communityhero_venue overrides)
        'venue_short': _ch_venue_sans_city(_ch_venue, _ch['city']) or _ch['city'],
        'venue_name': _ch_venue or _ch['venue_name'],
        # "City, Country" under the venue name (_ch_country), not the street
        'venue_line': _ch_place(_ch['city'], _ch.get('venue_address')),
        'venue_line_full': _ch_place_full(_ch['city'], _ch.get('venue_address')),
        'promo_code': str(context.get('communityhero_code', 'HERO30') or ''),
        'promo_label': str(context.get('communityhero_code_label', '30% off') or ''),
        # inside 14 days of the event the card shows the bigger discount (the page decides, on the day the card is drawn)
        'start_date': _d.date().isoformat() if _d else '',
        'promo_code_near': str(context.get('communityhero_code_near', 'HERO50') or ''),
        'promo_label_near': str(context.get('communityhero_code_near_label', '50% off') or ''),
        # every talk with a company (keynotes flagged) - the posts pick 3-5 of them at random, a keynote always in
        'pick_talks': _ch_pick_pool(),
        # a free event (Luma) has no discount: the page, the card and the texts say "Register for FREE" instead
        'is_free': bool(context.get('communityhero_free', _ch.get('is_free'))),
    }


context['hero_event'] = {
    'brand': _ch['brand'], 'brand_name': _ch['brand_name'], 'brand_color': str(context.get('brand_color') or '#333'), 'slug': _ch['slug'],
    'event_name': _ch['event_name'], 'city': _ch['city'], 'date': _ch['date'], 'month_day': _ch['month_day'],
    'event_url': _ch['event_url'], 'tickets_url': _ch['tickets_url'], 'venue_name': _ch['venue_name'], 'attendees': _ch['attendees'],
    'banner': _ch_banner, 'blurb_short': _ch_first,
    'speakers_n': len(_about_talks),
    'topics': [t['category'] for t in (context.get('about_topics') or []) if t.get('category') != '...and more'][:5],
    'companies': list(context.get('about_companies') or [])[:6],
    'keynotes': [k.get('name', '') for k in keynotes if k.get('name')][:3],
    'topic_talks': _ch_topic_talks,
    # the share card (1500x1500, drawn in the browser): the brand wordmark the hero of the event page uses, root-absolute
    # because home assets are copied to the site root, and the event line = the event name without the brand
    'wordmark': {'llmday': '/assets/LLMday Sticker.png', 'sreday': '/assets/images/sreday_square.png',   # the SRE/DAY outline logo, as on the teasers (Marek 2026-10-06)
                
                 'platformday': '/assets/images/platformday_sticker.png',
                 'pec': '/assets/images/logo-token.png', 'prompt engineering conference': '/assets/images/logo-token.png'}.get(_ch['brand'], ''),
    'subtitle': re.sub(r'^\s*' + re.escape(str(_ch['brand_name'])) + r'\s*', '', str(_ch['event_name']), flags=re.I).strip() or str(_ch['city']),
    'luma_url': context['waitlist_event']['rsvp_url'],   # the Luma page the hero applied on (falls back to the event's #tickets)
    # the card's date box (day without a leading zero, full month, weekday - no year) and venue bar: the short venue name
    # from metadata (venue_name) over the first two parts of the venue section's address, plus the hero ticket code
    **_ch_card_facts(),
}
_os.makedirs(BASE_FOLDER + "/communityhero", exist_ok=True)
with open(BASE_FOLDER + "/communityhero/index.html", "w", encoding="utf-8") as f:
    if (_og_home_meta or {}).get('communityhero_parked'):   # parked (home/metadata.yml): the old link leads to the event
        f.write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex, nofollow">'
                '<meta http-equiv="refresh" content="0; url=../"><title>%s</title><p><a href="../">%s</a></p></html>'
                % ((__import__('html').escape(str(context['hero_event']['event_name'])),) * 2))
    else:
        f.write(_hidden_page("communityhero.html"))
print("Writing out communityhero/index.html (hidden, not in sitemap)")
# ── END COMMUNITY HERO ──────────────────────────────────────────────────────

# HIDDEN PAGE: /<event>/teasers/ (the session teasers, redesigned by Marek 2026-10-04). One
# 1200x1200 social card per confirmed session (exported as a 1500x1500 PNG by _build/render_teasers.py) in the order
# of talks.csv, searchable by speaker, company and title, downloadable per sorting ("Download all" / "Download track N").
# The card: the brand's square logo top left (never typed out), the discount ball top right (20% off 3+ weeks before
# the event, 40% closer; SRE / LLM / PLAT / PEC + the percent; "FREE EVENT" for a free event), the conference name,
# the title (size tier by length, a line budget, orphan-free breaks: _tz_title_html here + the fit script in
# teasers.html), the headshot exactly as on the site, speaker + company (a panel of 3+ names drops the company and
# shows every full name on two lines), and a ticket with the date and "venue / City, Country" (the community hero
# facts above, same rules). Built after the community hero because it reuses hero_event.
def _tz_slug(s):
    return re.sub(r'[^a-z0-9]+', '-', str(s or '').lower()).strip('-')


_TZ_SCHEMES = {   # the community hero colour schemes (communityhero.html SCHEMES)
    'llmday': {'bg': ['#07261d', '#03120d', '#062019'], 'ramp': ['#a7f3d0', '#3db07f', '#26986a'], 'accent': '#6ee7b7', 'glow': '#3db07f',
               'sweeps': [['#3db07f', '#6ee7b7'], ['#26986a', '#3db07f']]},
    # SREday teasers: neon red -> purple -> blue (Marek 2026-10-06, option 5); the community hero keeps its own SCHEMES
    'sreday': {'bg': ['#0b0620', '#05030f', '#060c24'], 'ramp': ['#ff3b3b', '#b14cff', '#3b82ff'], 'accent': '#a5b4fc', 'glow': '#b14cff',
               'sweeps': [['#ff3b3b', '#b14cff'], ['#3b82ff', '#b14cff']]},
    'platformday': {'bg': ['#2b1606', '#120903', '#1f0c05'], 'ramp': ['#fde047', '#fb923c', '#ef4444'], 'accent': '#fbbf24', 'glow': '#f97316',
                    'sweeps': [['#f97316', '#fbbf24'], ['#ef4444', '#f97316']]},
    'pec': {'bg': ['#141031', '#07061a', '#0d1430'], 'ramp': ['#ef4444', '#f59e0b', '#facc15', '#22c55e', '#06b6d4', '#3b82f6', '#a855f7'],
            'accent': '#facc15', 'glow': '#a855f7', 'sweeps': None},
}
_TZ_SCHEMES['prompt engineering conference'] = _TZ_SCHEMES['pec']
# the square logo per brand (home assets are copied to the site root; the page sits at /<event>/teasers/), blend = how it
# is drawn ('screen' drops the black die-cut backing of a sticker), prefix = the discount code's
# the brand logos Marek picked for the cards (2026-10-07, from Dropbox _misc: sreday_sticker.svg, LLMDAY LOGO.png,
# PLATFORMday LOGO.png), trimmed web copies drawn exactly as they are - never blended or recoloured
_TZ_BRAND = {'sreday': ('../../assets/images/sreday_logo.png', 'normal', 'SRE'),
             'llmday': ('../../assets/images/llmday_logo.png', 'normal', 'LLM'),
             'platformday': ('../../assets/images/platformday_logo.png', 'normal', 'PLAT'),
             'pec': ('../../assets/images/icons/android-chrome-512x512.png', 'normal', 'PEC')}
_TZ_BRAND['prompt engineering conference'] = _TZ_BRAND['pec']
_tz_key = str(context['hero_event'].get('brand') or '').lower()
_tz_k = _TZ_SCHEMES.get(_tz_key) or {'bg': ['#08203a', '#040d1c', '#0a1235'], 'ramp': [str(context.get('brand_color') or '#333'), '#22d3ee', '#a855f7'],
                                     'accent': str(context.get('brand_color') or '#22d3ee'), 'glow': '#22d3ee',
                                     'sweeps': [['#22d3ee', str(context.get('brand_color') or '#333')], ['#a855f7', '#22d3ee']]}
_tz_logo, _tz_blend, _tz_prefix = _TZ_BRAND.get(_tz_key, ('', 'normal', str(context.get('brand_name', ''))[:4].upper()))
# the logo starts on the text column (Marek 2026-10-07: "the logos need to start visually aligned with the text"): its
# drawn ink, not its box, begins at x=74 like the title / name / bar below it. The box keeps 210 x 210 (contain, pinned
# left) and moves by the logo's own transparent margin, measured here; no Pillow or no file: the old 64 px box edge.
_TZ_INK_X = 74
_tz_logo_left = 64
if _tz_logo:
    try:
        from PIL import Image as _TzImage
        _tz_im = _TzImage.open(_tz_logo.replace('../../assets/', '../home/assets/', 1)).convert('RGBA')
        _tz_bb = _tz_im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
        if _tz_bb:
            _tz_logo_left = round(_TZ_INK_X - _tz_bb[0] * min(210 / _tz_im.width, 210 / _tz_im.height), 1)
    except Exception as _e:                                       # noqa: BLE001 - the card still renders, 10 px off
        print('WARN teasers: logo margin not measured (%s: %s)' % (type(_e).__name__, _e))


def _tz_ramp(angle=90):
    return 'linear-gradient(%ddeg, %s)' % (angle, ', '.join(_tz_k['ramp']))


def _tz_sweeps_svg(arcs=None):
    """the hero backdrop's glowing brand sweeps as one SVG (PEC: each carries the whole rainbow); arcs = one of the placements
    below (cx, cy, r, width, start / end angle, opacity, blur), the talk teasers' two sweeps by default"""
    defs, paths = [], []
    for i, (cx, cy, r, w, a0, a1, alpha, blur) in enumerate(arcs or [(1000, 560, 416, 112, -math.pi * .6, math.pi * .1, .4, 80),
                                                                     (160, 1120, 480, 96, -math.pi * .5, 0, .3, 64)]):
        cols = _tz_k['ramp'] if _tz_k['sweeps'] is None else _tz_k['sweeps'][i % len(_tz_k['sweeps'])]
        reach = 1 if _tz_k['sweeps'] is None else .55
        stops = ''.join('<stop offset="%.2f" stop-color="%s"/>' % (j / (len(cols) - 1) * reach, c) for j, c in enumerate(cols))
        if _tz_k['sweeps'] is not None:
            stops += '<stop offset="1" stop-color="#000" stop-opacity="0"/>'
        defs.append('<linearGradient id="tzg%d" gradientUnits="userSpaceOnUse" x1="%d" y1="%d" x2="%d" y2="%d">%s</linearGradient>'
                    '<filter id="tzf%d" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%d"/></filter>'
                    % (i, cx - r, cy - r, cx + r, cy + r, stops, i, blur // 2))
        x0, y0, x1, y1 = cx + r * math.cos(a0), cy + r * math.sin(a0), cx + r * math.cos(a1), cy + r * math.sin(a1)
        d = 'M%.1f %.1f A%d %d 0 %d 1 %.1f %.1f' % (x0, y0, r, r, 1 if abs(a1 - a0) > math.pi else 0, x1, y1)
        paths.append('<path d="%s" stroke="url(#tzg%d)" stroke-width="%d" fill="none" stroke-linecap="round" opacity="%.2f" filter="url(#tzf%d)"/>'
                     '<path d="%s" stroke="url(#tzg%d)" stroke-width="%d" fill="none" stroke-linecap="round" opacity="%.2f"/>'
                     % (d, i, w * 1.5, alpha, i, d, i, w, alpha * .9))
    return '<svg class="tz-sw" viewBox="0 0 1200 1200" aria-hidden="true"><defs>%s</defs>%s</svg>' % (''.join(defs), ''.join(paths))


# slime placements Marek picked from 15 proposals (2026-10-08, Desktop "Slime placements 16"): "sunrise" (two arcs rising from
# the bottom) for Duo cards, "waves" (three soft bands) for Trio cards, "corners" (an arc behind the top-left, one rising from the
# bottom-right; Marek's later pick for the sponsor / host cards); talk teasers keep the default
_TZ_CORNERS = [(120, 140, 400, 104, math.pi * .02, math.pi * .62, .34, 80), (1110, 1080, 430, 104, -math.pi, -math.pi * .42, .34, 80)]
_TZ_SUNRISE = [(600, 1250, 420, 100, -math.pi * .98, -math.pi * .02, .36, 84), (600, 1250, 600, 56, -math.pi * .95, -math.pi * .05, .2, 60)]
_TZ_WAVES = [(600, -1650, 2050, 64, math.pi * .35, math.pi * .65, .3, 60), (600, -1450, 2050, 64, math.pi * .35, math.pi * .65, .24, 60),
             (600, -1250, 2050, 64, math.pi * .35, math.pi * .65, .18, 60)]
# "halo": one ring open at the bottom round the logo, the Generic slime cover Marek picked (2026-10-08, "Generic covers v2")
_TZ_HALO = [(600, 470, 400, 100, -math.pi * 1.15, math.pi * .15, .34, 90)]


# ── title text rules (tuned on 100 real titles, Marek 2026-10-04) ──
_TZ_ARTICLES = {'a', 'an', 'the'}
_TZ_SHORT = {'a', 'an', 'the', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'and', 'or', 'nor', 'but', 'with', 'from', 'into', 'onto',
             'vs', 'vs.', 'via', 'is', 'are', 'as', 'its', 'your', 'our', 'my', 'their', '&', 'no', 'not', 'without'}
_TZ_NB = ' '
_TZ_TIERS = [(20, 64), (32, 58), (45, 56), (60, 54), (80, 50), (100, 48), (999, 44)]   # px on the 1200 card by characters
_TZ_LINES = [(22, 1), (44, 2), (64, 3), (84, 4), (999, 5)]                          # line budget by characters (5 at most)
_TZ_COL = 590                                                                         # the title column, px
_TZ_SEP = re.compile(r'(?<=\w[:?.!])\s+(?=\S)|\s+(?=[—–]\s)')


def _tz_title_size(text):
    return next(px for lim, px in _TZ_TIERS if len(text) <= lim)


def _tz_title_lines(text):
    return next(n for lim, n in _TZ_LINES if len(text) <= lim)


def _tz_deorphan(text):
    """a line never ends on "a" / "the" / "of"...: articles stick to their noun; other short words stick forward unless an
    article follows (then the article sticks instead); a dash sticks to the word before it; a chunk never holds more than three words"""
    words = text.split()
    out, run = [], 1
    for i, w in enumerate(words):
        out.append(w)
        if i == len(words) - 1:
            break
        nxt = words[i + 1]
        lw, ln = w.lower().strip('"“”‘’()'), nxt.lower().strip('"“”‘’()')
        glue = lw in _TZ_ARTICLES or ((lw in _TZ_SHORT or (len(lw) <= 2 and lw.isalnum())) and ln not in _TZ_ARTICLES) or nxt in ('—', '–')
        glue = glue and run < 3   # a chunk holds 3 words at most: "Go With AI Without Sharing" glued whole could not wrap
        out.append(_TZ_NB if glue else ' ')
        run = run + 1 if glue else 1
    return ''.join(out)


def _tz_tie_last(text, px):
    """never a lone last word: tie the last two chunks when the pair surely fits the column at this size"""
    chunks = text.split(' ')
    if len(chunks) > 2 and len(chunks[-2]) + len(chunks[-1]) + 1 <= .95 * _TZ_COL / (.7 * px):
        return ' '.join(chunks[:-2]) + ' ' + chunks[-2] + _TZ_NB + chunks[-1]
    return text


def _tz_chunks_html(text, px):
    """escaped chunks (words glued by no-break spaces count as one) in spans the fit script measures; hyphenated words
    (open-source, 60-Day) never break at the hyphen"""
    from html import escape as _esc
    return ' '.join('<span class="w">%s</span>' % re.sub(r'(\S*\w-\w\S*)', r'<span class="nw">\1</span>', _esc(c))
                    for c in _tz_deorphan(text).split(' '))   # no last-pair tie: the fit's lone-word penalty handles it and big text can wrap


def _tz_title_html(text):
    """the title, plus a phrase break (<br class="sep">) at the first colon / ? / . / ! / dash outside quotation marks
    when both halves are real phrases; the fit script keeps or drops it, whichever reads better"""
    text = re.sub(r'\s+-\s+', ' \u2013 ', text)               # a spaced hyphen is a dash: "Invisible Data – The Largest..."
    px = _tz_title_size(text)
    m = next((x for x in _TZ_SEP.finditer(text) if sum(text[:x.start()].count(q) for q in '"“”') % 2 == 0), None)
    if m and m.start() >= 8 and _tz_title_lines(text) > 1 and len(text) - m.end() >= 8:
        return _tz_chunks_html(text[:m.start()], px) + '<br class="sep">' + _tz_chunks_html(text[m.end():], px)
    return _tz_chunks_html(text, px)


def _tz_name_lines(name):
    """1-2 speakers: the name as written. A panel (3+): every full name over two balanced lines"""
    sp = [s for s in re.split(r'\s*,\s*|\s*&\s*|\s+and\s+', name or '') if s.strip()]
    if len(sp) < 3:
        return [name]
    best = None
    for k in range(1, len(sp)):
        rest = sp[k:]
        a = ', '.join(sp[:k]) + ','
        b = ('& ' + rest[0]) if len(rest) == 1 else ', '.join(rest[:-1]) + ' & ' + rest[-1]
        if best is None or abs(len(a) - len(b)) < best[0]:
            best = (abs(len(a) - len(b)), [a, b])
    return best[1]


def _tz_opposite(hexc):
    """the download arrow's colour (Marek 2026-10-04): the brand colour's complementary hue (opposite on the colour
    wheel), darkened until it reads on the white disc (contrast 4.5:1 or more)"""
    import colorsys
    try:
        rgb = [int(str(hexc).lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError:
        return '#222'
    h, l, sat = colorsys.rgb_to_hls(*rgb)
    h, l = (h + .5) % 1, min(l, .42)

    def contrast(c):
        lin = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return 1.05 / (.2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2] + .05)
    c = colorsys.hls_to_rgb(h, l, sat)
    while contrast(c) < 4.5 and l > .1:
        l -= .02
        c = colorsys.hls_to_rgb(h, l, sat)
    return '#%02x%02x%02x' % tuple(round(x * 255) for x in c)


# the ball: a free event says FREE EVENT; otherwise 20% off 3+ weeks before the event (the day this build runs), 40% closer
_tz_days = None
try:
    _tz_days = (datetime.datetime.fromisoformat(str(context.get('start_time') or '')).date() - datetime.date.today()).days
except ValueError:
    pass
_tz_pct = 20 if _tz_days is None or _tz_days >= 21 else 40   # SRE40 / LLM40 / PLAT40 / PEC40 (Marek 2026-10-09, was 60)
context['tz'] = {
    'scheme': _tz_k, 'dl': _tz_opposite(context.get('brand_color') or '#333'), 'ramp': _tz_ramp(), 'ramp45': _tz_ramp(135), 'sweeps': _tz_sweeps_svg(), 'sweeps_sunrise': _tz_sweeps_svg(_TZ_SUNRISE), 'sweeps_waves': _tz_sweeps_svg(_TZ_WAVES), 'sweeps_corners': _tz_sweeps_svg(_TZ_CORNERS), 'sweeps_halo': _tz_sweeps_svg(_TZ_HALO), 'logo': _tz_logo, 'logo_left': _tz_logo_left, 'blend': _tz_blend,
    # PLATFORMday is free (Marek's rule), whatever Luma says - unless metadata says registration_free: false (London 2027 Q2 is paid)
    'free': bool(context['hero_event'].get('is_free')) or (_tz_key == 'platformday' and context.get('registration_free') is None),
    # Marek 2026-10-08: no ball at all unless the event is on Luma (and Luma answered) AND has a confirmed venue -
    # Tel Aviv (free, in10t registration) and Campinas (paid, venue TBC, no Luma yet) show no ball, never a code nobody can use
    'show': (bool(context.get('luma_connected')) or (_tz_key == 'platformday' and bool(context.get('luma_evt')))) and not context.get('venue_tbc'), 'pct': _tz_pct, 'code': '%s%d' % (_tz_prefix, _tz_pct),
    'conf': str(context['hero_event'].get('subtitle') or '').upper(),
    'day': context['hero_event'].get('day', ''), 'mon': str(context['hero_event'].get('month', ''))[:3].upper(),
    'weekday': context['hero_event'].get('weekday', ''),
    'venue': context['hero_event'].get('venue_short', ''), 'place': context['hero_event'].get('venue_line', ''),
    'place_full': context['hero_event'].get('venue_line_full', ''),
}
# City view (Marek 2026-10-11): the talk teasers' second look, "Modern | City view" on /<event>/teasers/ - the city's
# panorama behind the card instead of the slimes. One picture per city in <repo>/panoramas/, named as the event's city_name
# (Austin.png, NYC.png, San Francisco.png), shared by every edition in that city. Tinted here in the brand's colours (the soft
# duotone Marek picked: the picture's light mapped dark -> mid brand colour, fading into the background towards the footer)
# into teasers/city-<hash>.jpg; no picture for the city, or a past event, means no City view.
_TZ_CITY = {'llmday': ('#020c09', '#598f76', '#062019'), 'sreday': ('#04020c', '#73669e', '#0b0620'),
            'platformday': ('#0b0602', '#a07a3a', '#1f0c05'), 'pec': ('#04040f', '#66709c', '#0d1430')}
_TZ_CITY['prompt engineering conference'] = _TZ_CITY['pec']
context['tz']['city_bg'] = None
context['tz']['city_deep'] = _TZ_CITY.get(_tz_key, (None, None, _tz_k['bg'][2]))[2]   # the brand's deep shade (City view's left tint)
context['tz']['city_grey'] = None
# the host cards' venue photo and vignette (Marek 2026-10-11, "darken with dark {brand color} instead of just black"): the
# brand's mid colour (the City view's) multiplied over the photo at the share that darkens it as much as before, and a deep
# shade of it for the vignette
_tz_tint = _TZ_CITY.get(_tz_key, (None, _tz_k['accent'], None))[1]
_tz_rgb = [int(_tz_tint[i:i + 2], 16) for i in (1, 3, 5)]
_tz_lum = (.299 * _tz_rgb[0] + .587 * _tz_rgb[1] + .114 * _tz_rgb[2]) / 255
context['tz']['tint'] = _tz_tint
context['tz']['tint_k'] = round(1 / max(.2, 1 - _tz_lum), 3)            # multiply share per unit of darkening
context['tz']['tint_dark'] = '#%02x%02x%02x' % tuple(round(c * .28) for c in _tz_rgb)
_tz_city = str(context['hero_event'].get('city') or context.get('city_name') or '').strip().lower()
if _tz_city and not _EVENT_ENDED and _os.path.isdir('../panoramas'):
    _tz_pano = next((_f for _f in sorted(_os.listdir('../panoramas')) if _os.path.splitext(_f)[0].strip().lower() == _tz_city
                     and _os.path.splitext(_f)[1].lower() in ('.png', '.jpg', '.jpeg', '.webp')), None)
    if _tz_pano:
        try:
            import io as _tz_io, hashlib as _tz_hash
            from PIL import Image as _TzImage, ImageOps as _TzOps
            _lo, _hi, _bg = _TZ_CITY.get(_tz_key, (_tz_k['bg'][1], _tz_k['accent'], _tz_k['bg'][2]))
            _im = _TzOps.fit(_TzImage.open('../panoramas/' + _tz_pano).convert('RGB'), (1200, 1200), _TzImage.LANCZOS)
            _im = _TzOps.colorize(_im.convert('L'), black=_lo, white=_hi)
            # towards the footer the picture fades into the background: 0 down to 70%, 15% at 70%, 60% at 90%, 80% at the bottom
            def _tz_ramp_at(y, stops=((0, 0), (840, .15), (1080, .6), (1199, .8))):
                for (y0, v0), (y1, v1) in zip(stops, stops[1:]):
                    if y <= y1:
                        return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
                return stops[-1][1]
            _mask = _TzImage.new('L', (1, 1200)); _mask.putdata([round(255 * _tz_ramp_at(_y)) for _y in range(1200)])
            _im = _TzImage.composite(_TzImage.new('RGB', (1200, 1200), _bg), _im, _mask.resize((1200, 1200)))
            _buf = _tz_io.BytesIO(); _im.save(_buf, 'JPEG', quality=85, optimize=True)
            _tz_name = 'city-%s.jpg' % _tz_hash.md5(_buf.getvalue()).hexdigest()[:10]
            _os.makedirs(BASE_FOLDER + '/teasers', exist_ok=True)
            with open(BASE_FOLDER + '/teasers/' + _tz_name, 'wb') as _f:
                _f.write(_buf.getvalue())
            context['tz']['city_bg'] = _tz_name
            # the Flag covers (Marek 2026-10-13): the same panorama in plain grey at the PNG's own 1500 px, tinted in the
            # country's flag colours by the page script - one small file per event, no per-card work here
            _gr = _TzOps.autocontrast(_TzOps.fit(_TzImage.open('../panoramas/' + _tz_pano).convert('L'), (1500, 1500), _TzImage.LANCZOS), cutoff=1)
            _buf = _tz_io.BytesIO(); _gr.save(_buf, 'JPEG', quality=85, optimize=True)
            _tz_grey = 'city-grey-%s.jpg' % _tz_hash.md5(_buf.getvalue()).hexdigest()[:10]
            with open(BASE_FOLDER + '/teasers/' + _tz_grey, 'wb') as _f:
                _f.write(_buf.getvalue())
            context['tz']['city_grey'] = _tz_grey
            print('teasers: City view from panoramas/%s' % _tz_pano)
        except Exception as _e:                                   # noqa: BLE001 - no City view, the page still builds
            print('WARN teasers: panorama %s not used (%s: %s)' % (_tz_pano, type(_e).__name__, _e))
# YouTube thumbnails (Marek 2026-10-07): the second tab of /<event>/teasers/, one 1280x720 image per talk (rendered to
# PNG named after the speaker by _build/render_teasers.py, YouTube's size, under its 2 MB limit), after Marek's four samples: the brand name
# split around the headshot (SRE | DAY, LLM | DAY, PLAT FORM | DAY), PEC: its logo left, the headshot right.
# The fallback for an unknown brand types its name ('words', 'font'); the four brands never do.
_TH_BRANDS = {
    # every brand name is the real logo cut into pieces (Marek 2026-10-07: "the whole charm of them is that they use trimmed
    # logos, rather than reinterpreted fonts"): transparent, trimmed PNGs next to each logo in home/assets/images, cut from
    # sreday_square.png, llmday_sticker_new.png and platformday_sticker.png. imgs = [left, right] as [src, width px]; the
    # widths keep the logo's own proportions; img_top shifts the pair (their centre sits at img_top + 360).
    # SREday: Marek's own background picture, used as is (2026-10-08: red-purple-blue with film grain, no CSS gradient matches)
    'sreday': {'layout': 'split', 'bg': "#4f3a63 url('../../assets/images/sreday_thumb_bg.png') center / cover no-repeat", 'img_top': 20,
               'imgs': [['../../assets/images/sreday_sre.png', 295], ['../../assets/images/sreday_day.png', 318]]},
    'llmday': {'layout': 'split', 'bg': '#141414', 'img_top': 22,
               'imgs': [['../../assets/images/llmday_llm.png', 300], ['../../assets/images/llmday_day.png', 300]]},
    'platformday': {'layout': 'split', 'bg': '#0e0e0e', 'img_top': 35,
                    'imgs': [['../../assets/images/platformday_platform.png', 318], ['../../assets/images/platformday_day.png', 318]]},
    'pec': {'layout': 'logo', 'bg': 'linear-gradient(125deg, #3d1c4f 0%, #2a2466 45%, #1a2a8c 100%)', 'logo': '../../assets/images/logo-token.png'},
}
_TH_BRANDS['prompt engineering conference'] = _TH_BRANDS['pec']
context['th'] = _TH_BRANDS.get(_tz_key) or {'layout': 'split', 'bg': '#111', 'words': [str(context.get('brand_name', '')), ''],
                                            'font': "900 120px 'Montserrat', sans-serif", 'color': str(context.get('brand_color') or '#fff')}
# Sponsor cards (Marek 2026-10-07): the third tab of /<event>/teasers/ (#sponsors), 1200x1200 cards exported as 1500x1500
# PNGs by _build/render_teasers.py, like the talk teasers. Same frame as a talk teaser (brand logo, event line, code ball,
# date/venue ticket, sweeps); in the middle a big HOST / SPONSOR / PARTNER in the brand colour and the logo, untouched,
# maxed out in a white circle. On top the host (the sponsor whose name is in the venue name, or `host: true` on its
# sponsors entry in metadata.yml): one card per venue photo (venue-1..3), never the ING Cedar placeholders new events ship
# with. Then one card per sponsor, then per partner - sponsor or partner by the lists that hold everywhere
# (../partners.yaml: non_sponsor_orgs, community_partners, sister_conferences_job_boards, minor_companies = partner;
# hidden_duplicates get no card; Reliaburger is not listed there, so it is a sponsor). The host list for the front page (front_page_partners) does not count here.
_SP_PLACEHOLDER_MD5 = {'f9506377aab307012c4c3be41b572b1c', '4bd670b2998b63c3865770dfa8e948cd', 'ddb05183a86250b940d6e9b285fd4859',   # ING Cedar (2026-amsterdam-q4)
                       '707a55be1a750e0cc3ee59f8b385f2fe', 'd8aa81e8207d86385b6ea397b1dca694', '0e06bc4a4f01c9346b878d3d86e52952'}   # the same photos as _event_template ships them (1320x740)
try:
    with open('../partners.yaml', encoding='utf-8') as _f:
        _pcfg = yaml.load(_f, Loader=yaml.FullLoader) or {}
    _sp_partner_logos = {str(l).lower() for _k in ('non_sponsor_orgs', 'community_partners', 'sister_conferences_job_boards', 'minor_companies')
                         for l in (_pcfg.get(_k) or [])}
    _sp_hidden_logos = {str(l).lower() for l in (_pcfg.get('hidden_duplicates') or [])}
except OSError:                                               # no partners.yaml: the sponsorship page's exclusion list
    _sp_partner_logos, _sp_hidden_logos = {l.lower() for l in _sp_exclude_logos}, set()
_sp_venue_words = ' %s ' % re.sub(r'[^a-z0-9]+', ' ', ' '.join([str(context['hero_event'].get('venue_short', '')), str(context.get('location_string', ''))]).lower()).strip()
_sp_venue_txt = _sp_venue_words.replace(' ', '')
# the venue's own name squeezed ("House of AI" -> houseofai): a logo with exactly that name is the host, even when it is listed
# as a partner elsewhere (Marek 2026-10-08: House of AI hosts LLMday Hamburg)
_sp_venue_own = re.sub(r'[^a-z0-9]+', '', str(context['hero_event'].get('venue_short') or str(context.get('location_string', '')).split(',')[0]).lower())
_sp_photos = []
import hashlib as _hashlib
for _n in (1, 2, 3):
    try:
        with open('assets/images/venue/venue-%d.jpg' % _n, 'rb') as _f:
            if _hashlib.md5(_f.read()).hexdigest() not in _SP_PLACEHOLDER_MD5 or 'ingcedar' in _sp_venue_txt:
                _sp_photos.append('../assets/images/venue/venue-%d.jpg' % _n)
    except OSError:
        pass
_SP_DARK = (-50, -40, -30, -20, -10, 0, 10, 20, 30, 40, 50, 60, 70, 80)
context['sp_host_photos'] = len(_sp_photos)
context['sp_groups'] = {'Host': [], 'Sponsor': [], 'Partner': []}
for _s in context.get('sponsors') or []:
    _logo = str((_s or {}).get('logo') or '').strip()
    if not _logo or _logo.lower() in _sp_hidden_logos:
        continue
    _stem = re.sub(r'\.[a-z0-9]+$', '', _logo.lower())
    _words = ' %s ' % re.sub(r'[^a-z0-9]+', ' ', _stem).strip()          # whole words only: "ing" is not in "Building"
    _nm = str(_s.get('name') or '').strip() or _normalize_company_name(re.sub(r'[-_]+', ' ', _stem).title())
    _safe = re.sub(r'[\\/:*?"<>|]+', '', _nm)
    if _sp_venue_own and re.sub(r'[^a-z0-9]+', '', _stem) == _sp_venue_own and not _s.get('name'):
        _nm = str(context['hero_event'].get('venue_short') or _nm)        # "House of AI", not "Houseofai" from the file name
        _safe = re.sub(r'[\\/:*?"<>|]+', '', _nm)
    if _s.get('host') or (_sp_venue_own and re.sub(r'[^a-z0-9]+', '', _stem) == _sp_venue_own) or (_words.strip() and _words in _sp_venue_words and _logo.lower() not in _sp_partner_logos):
        for _i, _ph in enumerate(_sp_photos or ['']):
            _base = '%s - Host%s' % (_safe, (' %d' % (_i + 1)) if len(_sp_photos) > 1 else '')
            # the page's lighter/darker slider (Marek 2026-10-07, widened 2026-10-08) picks one of these: every venue picture
            # rendered 50% lighter to 80% darker than the standard card (0 = the 85% brightness one, keeps its file name)
            for _d in (_SP_DARK if _ph else (0,)):
                context['sp_groups']['Host'].append({'name': _nm, 'role': 'Host', 'logo': '../sponsors/' + _logo, 'photo': _ph,
                                                     'v': _i + 1, 'dark': _d, 'bright': round(.85 * (1 - _d / 100), 3),
                                                     'file': _base + (' - darker %d' % _d if _d > 0 else ' - lighter %d' % -_d if _d < 0 else '') + '.png'})
    else:
        _role = 'Partner' if _logo.lower() in _sp_partner_logos else 'Sponsor'
        context['sp_groups'][_role].append({'name': _nm, 'role': _role, 'logo': '../sponsors/' + _logo, 'photo': '',
                                            'file': '%s - %s.png' % (_safe, _role)})
context['sp_cards'] = context['sp_groups']['Host'] + context['sp_groups']['Sponsor'] + context['sp_groups']['Partner']
# Generic covers (Marek 2026-10-08, the "Generic" tab): the event's own logo - drawn exactly as it is, never trimmed,
# recoloured or glowing - big in the middle, then city and date, over the venue photos (the real ones; placeholders don't count)
_GN_SITE = {'sreday': 'sreday.com', 'llmday': 'llmday.com', 'platformday': 'platformday.com', 'pec': 'promptengineering.rocks'}
try:
    _gn_day = datetime.datetime.fromisoformat(str(context.get('start_time') or ''))
    _gn_date = '%s · %d %s %d' % (_gn_day.strftime('%A'), _gn_day.day, _gn_day.strftime('%B'), _gn_day.year)
except ValueError:
    _gn_date = str(context.get('date_string', ''))
# Flag covers (Marek 2026-10-13, "the duo/trio-tone that corresponds with national colors of the country"): each country's
# flag colours in flag order (top to bottom, left to right), as they are. Black and white are left out ("if the flag has black
# or white, ignore those colors"); the covers take three colours, so a two-colour result gets a dark blend of its two in the
# middle and a single colour a light tint and a deep shade of itself (_gn_flag_tones). No country here = no Flag covers.
_GN_FLAGS = {
    'united states': ['#B31942', '#FFFFFF', '#0A3161'], 'united kingdom': ['#C8102E', '#FFFFFF', '#012169'],
    'netherlands': ['#AE1C28', '#FFFFFF', '#21468B'], 'poland': ['#FFFFFF', '#DC143C'],
    'germany': ['#000000', '#DD0000', '#FFCE00'], 'france': ['#002654', '#FFFFFF', '#ED2939'],
    'spain': ['#AA151B', '#F1BF00', '#AA151B'], 'portugal': ['#046A38', '#DA291C', '#FFE900'],
    'italy': ['#008C45', '#FFFFFF', '#CD212A'], 'ireland': ['#169B62', '#FFFFFF', '#FF883E'],
    'belgium': ['#000000', '#FDDA24', '#EF3340'], 'brazil': ['#009C3B', '#FFDF00', '#002776'],
    'uruguay': ['#0038A8', '#FFFFFF', '#FCD116'], 'india': ['#FF9933', '#FFFFFF', '#138808'],
    'israel': ['#FFFFFF', '#0038B8'], 'canada': ['#D80621', '#FFFFFF'],
    'switzerland': ['#DA291C', '#FFFFFF'], 'austria': ['#C8102E', '#FFFFFF', '#C8102E'],
    'sweden': ['#006AA7', '#FECC00'], 'denmark': ['#C8102E', '#FFFFFF'],
    'norway': ['#BA0C2F', '#FFFFFF', '#00205B'], 'finland': ['#FFFFFF', '#002F6C'],
    'czechia': ['#FFFFFF', '#D7141A', '#11457E'], 'czech republic': ['#FFFFFF', '#D7141A', '#11457E'],
    'singapore': ['#EF3340', '#FFFFFF'], 'australia': ['#00008B', '#FFFFFF', '#E4002B'],
    'mexico': ['#006847', '#FFFFFF', '#CE1126'],
}


def _gn_flag_tones(flag):
    """the flag's colours without black and white (and without repeats: Spain's red-yellow-red is two colours), made up to three"""
    def rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    def hexs(c): return '#%02X%02X%02X' % tuple(max(0, min(255, round(v))) for v in c)
    cols = []
    for h in flag or []:
        c = rgb(h); lum = (.299 * c[0] + .587 * c[1] + .114 * c[2]) / 255; sat = (max(c) - min(c)) / 255
        if sat < .15 and (lum < .2 or lum > .85) or h.upper() in cols:   # black or white (navy blues stay: they are saturated)
            continue
        cols.append(h.upper())
    if not cols:
        return None
    if len(cols) == 1:
        c = rgb(cols[0])
        return [hexs([v + (255 - v) * .35 for v in c]), cols[0], hexs([v * .4 for v in c])]
    if len(cols) == 2:
        a, b = rgb(cols[0]), rgb(cols[1])
        return [cols[0], hexs([(x + y) / 2 * .35 for x, y in zip(a, b)]), cols[1]]
    return cols[:3]


context['gn'] = {'photos': [('../' + p[3:]) if p.startswith('../') else p for p in _sp_photos],   # as seen from /<event>/teasers/
                 'city': ' · '.join(x.strip() for x in str(context['tz'].get('place_full') or context['tz'].get('place') or context.get('location_string', '')).split(',') if x.strip()),
                 'date': _gn_date, 'venue': context['tz'].get('venue', ''),
                 # SREday: the clean square logo from Marek's picked covers (the card logo carries a grey backing); the file as it is
                 'logo': '../../assets/images/sreday_square.png' if _tz_key == 'sreday' else _tz_logo,
                 'flag': None,
                 'site': _GN_SITE.get('pec' if _tz_key == 'prompt engineering conference' else _tz_key, '')}
context['gn']['flag'] = _gn_flag_tones(_GN_FLAGS.get(context['gn']['city'].split(' · ')[-1].strip().lower())) if ' · ' in context['gn']['city'] else None
# the logos in sponsors/ sit in padded squares; the cards use copies trimmed to the logo itself (only empty or white margin
# cut, nothing else touched) so the circle can max the logo out by its real shape. No Pillow: the padded files are used.
_sp_trimmed = {}
try:
    from PIL import Image as _Image, ImageChops as _Chops
    _os.makedirs(BASE_FOLDER + '/teasers/sp-logos', exist_ok=True)
    for _c in context['sp_cards']:
        _src = _c['logo'][3:]                                     # '../sponsors/x.png' as seen from teasers/ -> 'sponsors/x.png'
        if _src not in _sp_trimmed:
            _im = _Image.open('../' + _src)
            _im = _im.convert('RGBA') if (_im.mode in ('RGBA', 'LA', 'P') and 'transparency' in _im.info) or _im.mode in ('RGBA', 'LA') else _im.convert('RGB')
            if _im.mode == 'RGBA' and _im.getchannel('A').getextrema()[0] < 250:
                _bb = _im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
            else:                                                 # no transparency: trim the white margin
                _bb = _Chops.difference(_im.convert('RGB'), _Image.new('RGB', _im.size, (255, 255, 255))).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
            _name = re.sub(r'\.[a-z0-9]+$', '', _os.path.basename(_src)) + '.png'
            (_im.crop(_bb) if _bb else _im).save(BASE_FOLDER + '/teasers/sp-logos/' + _name)
            _sp_trimmed[_src] = 'sp-logos/' + _name
        _c['logo'] = _sp_trimmed[_src]
except Exception as _e:                                           # noqa: BLE001 - a broken logo must not break the build
    print('WARN sponsor cards: logos not trimmed (%s: %s)' % (type(_e).__name__, _e))
context['teaser_talks'] = []
_tz_shown ={id(_x) for _x in keynotes + talks}              # confirmed sessions (each repo sorts its rows into these)
# a title that only says the talk isn't ready ("Coming Soon", "Title TBC", "Keynote - TBD", "???") greys the card out like a
# missing one (Marek 2026-11-05): every piece between - | : / , ( ) must be one of these
_TZ_PLACEHOLDERS = {
    'tbd', 'tba', 'tbc', 'tbs', 'tbh', 'to be announced', 'to be confirmed', 'to be decided', 'to be determined',
    'to be defined', 'to be revealed', 'to be shared', 'to be updated', 'to be added', 'to be finalised', 'to be finalized',
    'to come', 'coming soon', 'coming shortly', 'soon', 'announced soon', 'announcing soon', 'revealed soon', 'reveal soon',
    'more soon', 'more to come', 'details soon', 'more details soon', 'details to follow', 'stay tuned', 'watch this space',
    'under wraps', 'will be announced', 'will be announced soon', 'will be confirmed', 'pending', 'title pending',
    'topic pending', 'title tbd', 'title tbc', 'title tba', 'talk tbd', 'talk tbc', 'talk tba', 'topic tbd', 'topic tbc',
    'topic tba', 'session tbd', 'session tbc', 'keynote tbd', 'keynote tbc', 'title coming soon', 'talk title coming soon',
    'topic coming soon', 'talk coming soon', 'session coming soon', 'abstract coming soon', 'title to be announced',
    'title to be confirmed', 'talk to be announced', 'topic to be announced', 'placeholder', 'untitled', 'untitled talk',
    'no title', 'title', 'talk', 'topic', 'session', 'keynote', 'secret', 'secret talk', 'mystery talk', 'surprise',
    'surprise talk', 'wip', 'work in progress', 'draft', 'na', 'none', 'null', 'xxx', 'lorem ipsum', 'later',
}
def _tz_placeholder_title(_s):
    _s = re.sub(r'\bn/a\b', 'na', str(_s or '').lower().replace('\u2019', "'"))
    _s = re.sub(r"[^\w\s'|:/,;()\[\]\u2013\u2014-]", ' ', _s)    # emoji, ?, !, ... and other decoration
    _parts = [re.sub(r'\s+', ' ', _p).strip(" '") for _p in re.split(r'[-\u2013\u2014|:/,;()\[\]]+', _s)]
    return all(_p in _TZ_PLACEHOLDERS for _p in _parts if _p)
for _t in talks_raw:                                         # spreadsheet order
    if id(_t) not in _tz_shown or _t.get('merged_into'):
        continue
    _name = (_t.get('name') or '').strip()
    _title = str(_t.get('title_display') or _t.get('title') or '').strip()
    if _title.lower().startswith('keynote:'):
        _title = _title[len('keynote:'):].strip()
    if not _name or _name.startswith('_'):
        continue
    # a card missing its photo or a real title is shown greyed out: no download, not in Download all / Duo / Trio /
    # Carousel, never rendered (Marek 2026-10-09)
    _missing = [_w for _w, _gone in (('title', _tz_placeholder_title(_title)),
                                     ('headshot', not _t.get('photo_url'))) if _gone]
    _title = _title or 'TBD'
    _org = (_t.get('organization') or '').strip()
    _lines = _tz_name_lines(_name)
    context['teaser_talks'].append({
        'title': _title, 'title_html': _tz_title_html(_title), 'size': _tz_title_size(_title), 'lines': _tz_title_lines(_title),
        'name': _name, 'name_lines': _lines, 'panel': len(_lines) > 1, 'organization': '' if len(_lines) > 1 else _org,
        'photo': ('../' + _t['photo_url']) if str(_t.get('photo_url') or '').startswith('../') else (_t.get('photo_url') or ''),
        'missing': ' and '.join(_missing),
        'track': str(_t.get('track') or '').strip(), 'day': str(_t.get('day') or '').strip(), 'kind': 'keynote' if _t in keynotes else _t.get('kind', 'talk'),
                '_id': id(_t), 'search': ' '.join([_name, _org, _title]).lower(),
        # sorting keys (Marek 2026-10-07): the first speaker's first / last name, and the website's order = the schedule
        # (day, start time, track as the site orders them)
        'first': (re.split(r'\s*(?:&|,|\band\b)\s*', _name)[0].split() or [''])[0].lower(),
        'last': (re.split(r'\s*(?:&|,|\band\b)\s*', _name)[0].split() or [''])[-1].lower(),
        '_web': (str(_t.get('day') or '1'), str(_t.get('start_time') or '~'),
                 tracks_ordered.index(_t.get('track')) if _t.get('track') in tracks_ordered else -1),
        'file': '%s-%s-%s.png' % (_tz_slug(_name), _tz_slug(context.get('brand_name', '')), _tz_slug(_ob_slug)),   # speaker first
    })
    _tz_seen = [x['file'] for x in context['teaser_talks'][:-1]]
    if context['teaser_talks'][-1]['file'] in _tz_seen:      # a second talk by the same speaker: -2, -3... (no overwriting)
        _base = context['teaser_talks'][-1]['file'][:-4]
        _n = 2
        while '%s-%d.png' % (_base, _n) in _tz_seen:
            _n += 1
        context['teaser_talks'][-1]['file'] = '%s-%d.png' % (_base, _n)
for _x in context['teaser_talks']:
    _x['cv_file'] = _x['file'][:-4] + '-city.png'          # its City view picture, next to it
# City view text around the speaker (Marek 2026-10-11, "the text might come into the transparent part of the speaker
# image"): the headshot (circle + head above it) drawn 760 px at 466 / 288 on the card - per 8 px band of card rows,
# from y 288, the leftmost x the picture is opaque at (1200: nothing there). The page flows the title round it.
if context['tz'].get('city_bg'):
    try:
        from PIL import Image as _TzImage
        _cv_edges = {}
        for _x in context['teaser_talks']:
            _f = '../speakers/' + _os.path.basename(str(_x.get('photo') or ''))
            if not _x.get('photo') or not _os.path.isfile(_f):
                continue
            if _f not in _cv_edges:
                _m = _TzImage.open(_f).convert('RGBA').getchannel('A').resize((760, 760), _TzImage.BILINEAR).point(lambda v: 255 if v > 48 else 0)
                _cv_edges[_f] = ','.join(str(466 + _bb[0] if _bb else 1200)
                                         for _bb in (_m.crop((0, _y, 760, _y + 8)).getbbox() for _y in range(0, 760, 8)))
            _x['cv_edge'] = _cv_edges[_f]
    except Exception as _e:                                       # noqa: BLE001 - the title keeps its plain column
        print('WARN teasers: City view outlines not measured (%s: %s)' % (type(_e).__name__, _e))
for _i, _x in enumerate(sorted(context['teaser_talks'], key=lambda x: x['_web'])):
    _x['web'] = _i                                            # position on the website (schedule order)
_th_seen = set()
for _x in context['teaser_talks']:                          # the talk's YouTube thumbnail, next to its teaser PNG: named just
    _base = re.sub(r'[\\/:*?"<>|]+', '', _x['name']).strip() or _x['file'][:-4]   # after the speaker (Marek 2026-10-07)
    _x['thumb'], _n = _base + '.png', 2
    while _x['thumb'] in _th_seen:                          # a second talk by the same speaker: "Name-2.png"
        _x['thumb'], _n = '%s-%d.png' % (_base, _n), _n + 1
    _th_seen.add(_x['thumb'])
# each talk page's social preview (og:image / twitter:image) is the talk's YouTube thumbnail (Marek 2026-10-08), the PNG
# _build/render_teasers.py puts next to the teasers page; a page with no thumbnail keeps the event's picture
import urllib.parse as _og_parse
def _og_talk_title(t):                                      # "Speaker: Talk title | LLMday Austin"
    _tt = str(t.get('title_display') or t.get('title') or '').strip()
    if _tt.lower().startswith('keynote:'):
        _tt = _tt[len('keynote:'):].strip()
    return '%s: %s | %s %s' % (str(t.get('name') or '').strip(), _tt, context.get('brand_name', ''), context.get('city_name', ''))
def _og_talk_desc(t):                                       # the abstract's first ~200 characters, cut at a word
    _a = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(t.get('abstract') or ''))).strip()
    return _a if len(_a) <= 200 else _a[:200].rsplit(' ', 1)[0].rstrip(',;:.-') + '...'
# DOWNLOAD SLIDES (Marek 2026-10-30): slides/<short_url>.pdf in the event folder (shipped by _build/deckdump_pull.py from
# the /deckdump/ uploads, or dropped in by hand) puts a "Download slides" button on that talk page from the day after the
# event: midnight after its last day, in the event's own timezone (the same moment deckdump_pull.py starts shipping;
# earlier than the 24 h "event over" switch). Only then is the PDF copied into static/, so a deck is never public before
# its talk.
def _slides_open():
    if _EVENT_ENDED:
        return True
    try:
        _st = datetime.datetime.fromisoformat(str(context.get('start_time') or ''))
    except ValueError:
        return False
    _tz = _st.tzinfo or datetime.timezone.utc
    _days = max(1, int(context.get('days') or 1))
    return datetime.datetime.now(_tz) >= datetime.datetime.combine(_st.date() + datetime.timedelta(days=_days), datetime.time(0, 0), _tz)
_SLIDES_OPEN = _slides_open()
def _slides_set(t):
    import shutil as _sl_shutil
    _src = os.path.join('slides', str(t.get('short_url') or '') + '.pdf')
    if _SLIDES_OPEN and os.path.isfile(_src):
        os.makedirs(BASE_FOLDER + '/slides', exist_ok=True)
        _sl_shutil.copyfile(_src, BASE_FOLDER + '/' + _src)
        t['slides_url'] = 'slides/' + t['short_url'] + '.pdf'
        t['slides_name'] = re.sub(r'[\/:*?"<>|]+', ' ', '%s - %s.pdf' % (str(t.get('name') or '').strip(), context['onboarding_event']['event_name']))
_th_by_talk = {_x['_id']: _x['thumb'] for _x in context['teaser_talks']}
def _aeo_talk(t):                                           # AEO: the talk page's own title, description and fact line
    _tt = _aeo_text(t.get('title_display') or t.get('title'))
    if _tt.lower().startswith('keynote:'):
        _tt = _tt[len('keynote:'):].strip()
    _who, _org = _aeo_text(t.get('name')), _aeo_text(t.get('organization'))
    _line = '%s%s at %s, %s, %s.' % ('Talk by ' + _who if _who else 'A talk', ' (%s)' % _org if _org else '',
                                    _aeo_name, context.get('date_string', ''), _aeo_city)
    return {'page_title': '%s: %s | %s' % (_who, _tt, _aeo_name) if _who else '%s | %s' % (_tt, _aeo_name),
            'page_description': _og_talk_desc(t) or _line, 'talk_line': _line, 'page_jsonld': _talk_video_ld(t)}
# VIDEO STRUCTURED DATA (Marek 2026-12-13: "we want robots to find it"): a talk page whose video is out carries a
# schema.org VideoObject, so search engines and AI assistants tie the YouTube video to this page (a link in a YouTube
# description is nofollow; this is the page's own claim). Modelled on Conf42's build/blog.py video_jsonld. While the
# release waits (video_waiting) nothing is added; the nightly build after the release adds it. _build/transcripts.py
# adds the transcript and its language into this block when the talk has one.
def _md_text(v):                                            # the abstract as plain text: markdown links/marks out
    v = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', str(v or ''))
    return _aeo_text(re.sub(r'(\*\*|__|`|^#+\s*)', '', v, flags=re.M))
def _talk_video_ld(t):
    _m = re.search(r'/embed/([\w-]{11})', str(t.get('youtube_embed_url') or ''))
    if not _m or t.get('video_waiting'):
        return ''
    _vid = _m.group(1)
    _tt = _aeo_text(t.get('title_display') or t.get('title'))
    if _tt.lower().startswith('keynote:'):
        _tt = _tt[len('keynote:'):].strip()
    _thumbs = []
    if id(t) in _th_by_talk:
        _thumbs.append('https://%s/%s/teasers/%s' % (context['brand_domain'], _aeo_folder, _og_parse.quote(_th_by_talk[id(t)])))
    _thumbs.append('https://i.ytimg.com/vi/%s/hqdefault.jpg' % _vid)
    _ld = {'@context': 'https://schema.org', '@type': 'VideoObject',
           'name': _tt or _aeo_name,
           'description': (_md_text(t.get('abstract')) or _tt or _aeo_name)[:2000],
           'thumbnailUrl': _thumbs,
           'embedUrl': 'https://www.youtube.com/embed/' + _vid,
           'url': _aeo_url + str(t.get('short_url') or '').replace('.html', '') + '.html',
           'inLanguage': 'en',
           'publisher': {'@type': 'Organization', 'name': context.get('brand_name', ''), 'url': _aeo_site}}
    _rel = _vr_at
    if _rel:
        _ld['uploadDate'] = _rel.isoformat()
    _rec = {'@type': 'Event', '@id': _aeo_url + '#event', 'name': _aeo_name, 'url': _aeo_url,
            'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode', 'location': _aeo_ld['location']}
    for _k in ('startDate', 'endDate'):
        if _aeo_ld.get(_k):
            _rec[_k] = _aeo_ld[_k]
    _ld['recordedAt'] = _rec
    _who = _aeo_persons(t)
    if _who:
        _ld['author'] = _who
    _kw = []
    _trk = _aeo_text(t.get('track'))
    _trk = '' if re.fullmatch(r'(?i)(track\s*)?[\w]?\d*', _trk) else _trk    # "1", "Track 2", "A": a room, not a topic
    for _k in (_trk, context.get('brand_name', ''), _aeo_name):
        if _k and _k.casefold() not in {x.casefold() for x in _kw}:
            _kw.append(_k)
    _ld['keywords'] = _kw
    return json.dumps(_ld, ensure_ascii=False, indent=1).replace('</', '<\\/')
for talk in _talk_pages:
    _slides_set(talk)
    _ctx = dict(context, **_aeo_talk(talk))
    if id(talk) in _th_by_talk:
        _ctx = dict(_ctx, og_type='article', og_title=_og_talk_title(talk), og_description=_og_talk_desc(talk), og_image_url='https://%s/%s/teasers/%s' % (context['brand_domain'], _os.path.basename(_os.getcwd()),
                                                                        _og_parse.quote(_th_by_talk[id(talk)])))
    with open(BASE_FOLDER + "/" + talk.get("short_url").replace(".html","")  + ".html", "w", encoding="utf-8") as f:
        f.write(env.get_template("talk.html").render(talk=talk, **_ctx))
# A link that went out keeps working: metadata.yml "old_talk_links" (old page name: new page name) leaves a small
# page at the old address that sends the visitor on (2026-12-12: the 2022-2024 sheets lost their co-speaker column,
# which was part of seven talk addresses).
_live_pages = {t.get("short_url") for t in _talk_pages}
for _old, _new in (context.get('old_talk_links') or {}).items():
    if _new not in _live_pages:
        raise SystemExit("old_talk_links: %s points at %s, which is not a talk page of this event" % (_old, _new))
    if _old in _live_pages:
        continue
    with open(BASE_FOLDER + "/" + _old + ".html", "w", encoding="utf-8") as f:
        f.write('<!doctype html><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="%s.html">'
                '<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=%s.html">'
                '<a href="%s.html">This talk has moved</a>' % (_new, _new, _new))
_os.makedirs(BASE_FOLDER + "/teasers", exist_ok=True)
if context.get('event_thumb'):   # the thumbnail "on stage", saved next to the page (Media kit tab)
    with open(_os.path.join('..', 'home', _th_stage), 'rb') as _f, open(BASE_FOLDER + '/teasers/' + context['event_thumb'], 'wb') as _g:
        _g.write(_f.read())
    if context.get('event_square'):   # and the square one
        with open(_os.path.join('..', 'home', _th_stage[:-4] + '-square.jpg'), 'rb') as _f, open(BASE_FOLDER + '/teasers/' + context['event_square'], 'wb') as _g:
            _g.write(_f.read())
with open(BASE_FOLDER + "/teasers/index.html", "w", encoding="utf-8") as f:
    # the YouTube thumbnails never expire (Marek 2026-10-07: the talk videos go up after the event), so a past event's
    # teasers page stays up with that tab only; the teaser cards (discount codes, ticket) are dropped as before
    f.write(env.get_template("teasers.html").render(page="teasers.html", teasers_expired=_EVENT_ENDED, **context))
print("Writing out teasers/index.html (hidden, not in sitemap): %d cards" % len(context['teaser_talks']))

# HIDDEN PAGE: /<event>/invitation/ (speaker invitation letter, "convince your boss"). Same rules as onboarding.
_os.makedirs(BASE_FOLDER + "/invitation", exist_ok=True)
with open(BASE_FOLDER + "/invitation/index.html", "w", encoding="utf-8") as f:
    f.write(_hidden_page("invitation.html"))
print("Writing out invitation/index.html (hidden, not in sitemap)")

# HIDDEN PAGE: /<event>/onboardsponsor/ (sponsor onboarding form). Same rules as onboarding.
_os.makedirs(BASE_FOLDER + "/onboardsponsor", exist_ok=True)
with open(BASE_FOLDER + "/onboardsponsor/index.html", "w", encoding="utf-8") as f:
    f.write(_hidden_page("onboardsponsor.html", ended_cta_url=_next_sponsorship_url() if _EVENT_ENDED else "",
                         ended_cta_label="Sponsor our next event", ended_note="Looking to sponsor? Have a look at our next event."))
print("Writing out onboardsponsor/index.html (hidden, not in sitemap)")

# HIDDEN PAGE: /<event>/hello/ (the opening deck on the venue screen: Hello <city>, team, partners, sister brands,
# upcoming events; full-screen button). Built by _build/hello.py from hello-deck/hello.yaml + metadata; never breaks the build.
import hello as _hello
_hello.build(context, env, BASE_FOLDER)

# HIDDEN PAGE: /<event>/live/ (the schedule as it happens, for a screen at the venue: what's on in every room with the
# minutes left, what's next, the breaks; full-screen button). Built by _build/live.py from talks_by_tracks above; never
# breaks the build.
import live as _live
_live.build(context, env, BASE_FOLDER)

# SITEMAP
print(DIVIDER)
print("Generating sitemap.xml with %d items" % len(SITEMAP_URLS))
# every address = site + event folder + page (the event page itself first); no "last changed" stamp: a build time
# that is new every day tells a crawler nothing (AEO, 2026-12-12). The root /sitemap.xml lists this file.
with open(BASE_FOLDER + "/sitemap.xml", "w", encoding="utf-8") as f:
    template = env.get_template("sitemap.xml")
    f.write(template.render(urls=SITEMAP_URLS, sm_base=_aeo_url, **context))
