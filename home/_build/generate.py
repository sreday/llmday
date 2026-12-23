#!/usr/bin/env python3

import datetime
import re
import csv
import yaml
import markdown
import os
import shutil
import glob

from jinja2 import Environment, FileSystemLoader
from jinja_markdown import MarkdownExtension


def read_csv(path):
    """ Read the pre-process the CSV """
    items = []
    with open(path, 'r') as f:
        reader = csv.DictReader(f)
        for item in reader:
            item = dict(item)
            items.append(item)
    return items


DIVIDER = "#"*80
SITEMAP_URLS = []   

# init the jinja stuff
file_loader = FileSystemLoader("_templates")
env = Environment(loader=file_loader)
env.add_extension(MarkdownExtension)
# "[site.io](site.io)" (no https://) would link to a path on our own site and 404
_MD_BARE_HREF = re.compile(r'href="(?![a-zA-Z][a-zA-Z0-9+.-]*:|[/#.?])([^"\s/]+\.[a-zA-Z]{2,}(?:[/?#][^"]*)?)"')
env.filters["markdown"] = lambda x: _MD_BARE_HREF.sub(r'href="https://\1"', markdown.markdown(x))
# THE MENU FOLLOWS THE PAGE (Marek 2026-12-23): the ids of the sections a finished page really has; _templates/_base.html
# writes the menu from them. Same rule as sections() in _event_template/_build/generate.py.
def sections(page_html):
    page_html = re.sub(r"<!--.*?-->", "", str(page_html), flags=re.S)
    return [m.group(1) for m in re.finditer(r"<(?:section|div)\b(?![^>]*\sdata-soon\b)[^>]*?\sid=\"([^\"]+)\"", page_html)]
env.filters["sections"] = sections

# load the context from the metadata file
print(DIVIDER)
print("Loading context")
with open('metadata.yml') as f:
    context = yaml.load(f, Loader=yaml.FullLoader)
    BASE_FOLDER = "./" + context.get("base_folder")
for _key in ("events", "events_past"):
    context[_key] = context.get(_key) or []                  # an empty list in the yml reads as None


# OVER EVENTS MOVE TO PAST (Marek 2026-10-15): an upcoming event whose folder says event_state: after, or whose last
# day ended a full 24 h ago (in its own timezone), is built as the first past event. In memory only: archive_events.py moves
# the entry in metadata.yml; the daily scheduled build picks that moment up. The rule is in ../_build/event_time.py.
import sys as _et_sys
_et_sys.path.insert(0, "../_build")
import event_time as _event_time


def _folder_meta(folder):
    try:
        with open("../" + folder + "/metadata.yml", encoding="utf-8") as _f:
            return yaml.load(_f, Loader=yaml.FullLoader) or {}
    except (OSError, yaml.YAMLError):
        return {}


_now_past = []
for _e in context.get("events") or []:
    if str((_e or {}).get("url") or "").startswith("./"):
        _m = _folder_meta(str(_e["url"]).strip("./").rstrip("/"))
        if _event_time.over(_m):
            _now_past.append((str(_m.get("start_time") or ""), _e))
_now_past = [e for _s, e in sorted(_now_past, key=lambda x: x[0])]
if _now_past:
    context["events"] = [e for e in context["events"] if e not in _now_past]
    context["events_past"] = list(reversed(_now_past)) + (context.get("events_past") or [])   # latest first
    print("Over, moved to past events: %s" % ", ".join(str(e.get("name")) for e in _now_past))


# THE PLAYLIST BUTTON FOLLOWS THE VIDEOS (Marek 2026-12-23: "there are videos listed, but on the main website, the playlist is not
# listed. So let's make sure this never happens again"): an event whose talks have videos always gets the button on its card. It
# leads to the playlist typed here or in the event's metadata.yml, else YouTube plays the talk videos as one list. Until the videos
# open (videos_at in ../_build/event_time.py, the event pages read the same rule) the button of a past event stands in light blue,
# leads nowhere and says in how many days: playlist_soon, _templates/index.html.
def _folder_videos(folder):
    try:
        with open("../" + folder + "/_db/talks.csv", encoding="utf-8", errors="replace", newline="") as _f:
            return [_r.get("YouTube") for _r in csv.DictReader(_l.replace("\0", "") for _l in _f)]
    except (OSError, csv.Error):
        return []


for _e in (context.get("events") or []) + (context.get("events_past") or []):
    _u = str((_e or {}).get("url") or "")
    if not _u.startswith("./"):
        continue
    _folder = _u.strip("./").rstrip("/")
    _m = _folder_meta(_folder)
    _list = _e.get("youtube_playlist") or _m.get("youtube_playlist") or _event_time.playlist(_folder_videos(_folder), _e.get("name"))
    _at = _event_time.videos_at(_m)
    if _list and _at and datetime.datetime.now(datetime.timezone.utc) < _at:
        if _event_time.over(_m):
            _e["playlist_soon"], _e["playlist_at"] = _list, _at
        _list = None
    _e["youtube_playlist"] = _list

# EVENT CARDS "ON STAGE" (Marek 2026-12-23), parked on the home page since the same evening: "For the main website, we'll roll back the old visuals for now, I like them more." The code stays: an
# event whose photo_url is its picture in assets/stage/cards/ gets the live card back (cards.js lays it over the picture under the mouse). Those pictures are the events' link previews and
# thumbnails now (/<event>/teasers/), made by _assets/stage-cards/make_cards.py from the same numbers in stage_cards.json.
import json as _cards_json
try:
    with open("stage_cards.json", encoding="utf-8") as _f:
        _stage_cards = _cards_json.load(_f)
except (OSError, ValueError) as _err:
    _stage_cards = {}
    print("WARN: event cards on stage: %s" % _err)
for _e in (context.get("events") or []) + (context.get("events_past") or []):
    _u = str((_e or {}).get("url") or "").strip("./").rstrip("/")
    if (_stage_cards.get(_u) or {}).get("at") and "/stage/cards/" in str(_e.get("photo_url") or ""):
        _e["stage_card"] = _stage_cards[_u]
        try:
            with open("../" + _u + "/metadata.yml", encoding="utf-8") as _f:
                _day = str((yaml.load(_f, Loader=yaml.FullLoader) or {}).get("date_string") or "")
        except (OSError, yaml.YAMLError):
            _day = ""
        if _day and re.sub(r",?\s*\d{4}\s*$", "", _day) != _e["stage_card"].get("date"):
            print("WARN: the card of %s says %s, the event is on %s: run _assets/stage-cards/make_cards.py %s" % (_u, _e["stage_card"].get("date"), _day, _u))

# THE CITY SLIDES BEHIND THE WORDS of an event card (Marek 2026-12-23): its picture in two layers, pan/<name>.<sha of the picture>-city.webp and -words.webp, made by
# _assets/event-cards/split_cards.py (the Makefile runs it for every card that has none). A card without them, or whose picture changed since, stays still.
import hashlib as _pan_hashlib
for _e in (context.get("events") or []) + (context.get("events_past") or []):
    _p = str(_e.get("photo_url") or "")
    if _p.startswith("./assets/images/events/") and not _e.get("stage_card"):
        try:
            with open(_p, "rb") as _f:
                _p = "./assets/images/events/pan/%s.%s" % (os.path.splitext(os.path.basename(_p))[0], _pan_hashlib.sha1(_f.read()).hexdigest()[:8])
        except OSError:
            continue
        if os.path.exists(_p + "-city.webp") and os.path.exists(_p + "-words.webp"):
            _e["pan"] = _p
        else:
            print("WARN: the card of %s stays still: run _assets/event-cards/split_cards.py" % _e.get("name"))

# read the csv
context["testimonials"] = read_csv("./_db/testimonials.csv")
context["ambassadors"] = read_csv("./_db/ambassadors.csv")

# DYNAMIC STATS
print(DIVIDER)
print("Calculating dynamic stats")

# Events = total event entries in metadata (excludes meetups)
_events_count = (
    len(context.get("events") or []) +
    len(context.get("events_past") or [])
)
print(f"  Events: {_events_count}")

# Countries = unique countries derived from event folder names
_CITY_COUNTRY = {
    "london": "UK", "amsterdam": "Netherlands", "san-francisco": "USA",
    "nyc": "USA", "paris": "France", "cologne": "Germany", "munich": "Germany",
    "campinas": "Brazil", "chennai": "India", "bangalore": "India",
    "lisbon": "Portugal", "barcelona": "Spain", "redmond": "USA",
    "austin": "USA", "seattle": "USA", "warsaw": "Poland",
    "brussels": "Belgium", "tokyo": "Japan", "berlin": "Germany",
    "zurich": "Switzerland", "dublin": "Ireland", "stockholm": "Sweden",
    "singapore": "Singapore", "sydney": "Australia",
}
_countries = set()
for _mf in glob.glob("../20*/metadata.yml"):
    _folder = os.path.basename(os.path.dirname(_mf))
    _city_part = re.sub(r'^\d{4}-', '', _folder)
    _city_part = re.sub(r'-q\d+$', '', _city_part)
    _country = _CITY_COUNTRY.get(_city_part)
    if not _country:
        # fallback: parse location_string last segment
        try:
            _loc_data = yaml.load(open(_mf), Loader=yaml.FullLoader)
            _loc = str(_loc_data.get("location_string") or "")
            if _loc:
                _last = _loc.split(",")[-1].strip()
                _NORMALIZE = {"US": "USA", "UK": "UK", "NL": "Netherlands",
                              "United States": "USA", "United Kingdom": "UK"}
                _country = _NORMALIZE.get(_last, _last)
        except Exception:
            pass
    if _country:
        _countries.add(_country)
print(f"  Countries: {len(_countries)} — {sorted(_countries)}")

# Speakers = unique speaker names across all event _db CSVs
_speakers = set()
for _csv_path in glob.glob("../20*/_db/*.csv"):
    try:
        with open(_csv_path, "r", encoding="utf-8", errors="replace") as _cf:
            _reader = csv.DictReader(_cf)
            for _row in _reader:
                _name = (_row.get("name") or _row.get("Name") or _row.get("speaker") or "").strip()
                # only who was actually on the site (Marek 2026-12-03): the lineups minus drafts, no-shows, declined -
                # the same live rule as the event pages (talk / keynote / workshop, legacy "confirmed"; _talk_kind below)
                _st = str(_row.get("status") or "").strip().lower()
                _on_site = not re.search(r"\bdraft\b|unconfirm|\bnot\s+(yet\s+)?(confirm|accept|select|attend|coming|speaking|sure)|(?<!not )(declin|reject|cancel|withdr)|no[\s_-]*show", _st) and ("keynote" in _st or "confirmed" in _st or re.search(r"\b(workshop|talk)\b", _st))
                if _name and not _name.startswith("_") and _on_site:
                    _speakers.add(_name)
    except Exception:
        pass
_spk_rem = len(_speakers) % 10
_spk_rounded = (len(_speakers) - _spk_rem) if _spk_rem <= 4 else (len(_speakers) + (10 - _spk_rem))
_spk_rounded = max(10, _spk_rounded)  # never show 0+ on a fresh brand
print(f"  Speakers: {len(_speakers)} raw -> {_spk_rounded}+")

# Attendees = sum of per-event attendee counts, rounded by remainder
_att_total = 0
for _mf in glob.glob("../20*/metadata.yml"):
    try:
        _att_data = yaml.load(open(_mf), Loader=yaml.FullLoader)
        _att_val = str(_att_data.get("attendees") or "0")
        _att_num = int(re.sub(r'[^\d]', '', _att_val) or 0)
        _att_total += _att_num
    except Exception:
        pass
_att_rem = _att_total % 100
_att_rounded = (_att_total + (100 - _att_rem)) if _att_rem >= 50 else (_att_total - _att_rem)
print(f"  Attendees: {_att_total} raw -> {_att_rounded}+")

context["counts"] = {
    "events":     f"{_events_count}+",
    "countries":  f"{len(_countries)}+",
    "speakers":   f"{_spk_rounded}+",
    "attendees":  f"{_att_rounded}+",
}
# one count for every page (finished events only, people not rows): _build/site_stats.py, 2026-12-15
# The counts as they are, not rounded up and without a "+" for show (Marek 2026-12-23). The attendees keep a "+" only
# while they include an event whose real number nobody knows (its own page says "150+" too).
try:
    import sys as _ss_sys
    _ss_sys.path.insert(0, "../_build")
    import site_stats as _ss
    _ss_d = _ss.site_stats("..")
    if _ss_d["events"]:
        context["counts"] = {
            "events":     _ss_d["events"],
            "countries":  _ss_d["countries"] or 1,
            "speakers":   _ss_d["speakers"],
            "attendees":  f"{_ss_d['attendees']}+" if _ss_d["attendees_open"] else _ss_d["attendees"],
        }
        print(f"  One count: {context['counts']}; attendees still an estimate: {', '.join(_ss_d['attendees_open']) or 'none'}")
except Exception as _ss_e:                               # noqa: BLE001
    print(f"  WARN site_stats: {_ss_e}")

# SPONSOR LOGOS CAROUSEL
# Scan the root sponsors/ folder for logos, deduplicate, sort
print(DIVIDER)
print("Scanning sponsor logos from ../sponsors")
SPONSORS_DEST = BASE_FOLDER + "/sponsors"
os.makedirs(SPONSORS_DEST, exist_ok=True)
seen = set()
sponsor_logos = []
for logo_path in sorted(glob.glob("../sponsors/*.png") + glob.glob("../sponsors/*.jpg")):
    filename = os.path.basename(logo_path)
    key = filename.lower()
    if key not in seen:
        seen.add(key)
        dest = os.path.join(SPONSORS_DEST, filename)
        shutil.copy2(logo_path, dest)
        sponsor_logos.append(filename)
        print(f"  {filename}")
sponsor_logos.sort(key=lambda x: x.lower())

# Split sponsors from partners via ../partners.yaml (shared with the event builds)
with open('../partners.yaml', encoding='utf-8') as _pf:
    _partners_config = yaml.load(_pf, Loader=yaml.FullLoader) or {}
_sp_exclude_logos = {
    l.lower()
    for _key in ('non_sponsor_orgs', 'community_partners', 'sister_conferences_job_boards', 'minor_companies')
    for l in (_partners_config.get(_key) or [])
}
_sp_hidden = {l.lower() for l in (_partners_config.get('hidden_duplicates') or [])}
# front_page_partners: partners in the two strips only; /status/ (below), the event pages and Badger's lead scanner treat them as before (Marek 2026-12-23)
_sp_partner = _sp_exclude_logos | {l.lower() for l in (_partners_config.get('front_page_partners') or [])}
partner_logos = sorted([l for l in sponsor_logos if l.lower() in _sp_partner and l.lower() not in _sp_hidden], key=lambda x: x.lower())
sponsor_logos = sorted([l for l in sponsor_logos if l.lower() not in _sp_partner and l.lower() not in _sp_hidden], key=lambda x: x.lower())
# the same logos on the three sites: what this repo does not have comes from the other two (Marek 2026-12-23, see ../_build/shared_logos.py)
import sys as _shl_sys
_shl_sys.path.insert(0, "../_build")
import shared_logos as _shl
sponsor_logos, partner_logos = _shl.share(str(context.get("brand_name") or "").lower(), SPONSORS_DEST, sponsor_logos, partner_logos, _sp_hidden)
context["sponsor_logos"] = sponsor_logos
context["partner_logos"] = partner_logos
print(f"  Total: {len(sponsor_logos)} sponsor logos, {len(partner_logos)} partner logos")

# CFP BUTTON ON THE EVENT CARDS (Marek 2026-09-20)
# Every "Upcoming conferences" card gets a "CFP" button next to "Explore" that opens the event's cfp_url.
# Same build-time rule as the event pages' CFP/Register pill (cfp_is_open in _event_template/_build/generate.py):
# cfp.ninja calls a CFP open only while cfp_status == "open" AND now < cfp_close_at; closed/reviewing/complete
# hide the button. Also hidden: no cfp_url, event_state "after", or cfp.ninja does not know the event yet (404,
# the button would lead nowhere). Network errors and SKIP_CFP_CHECK=1 keep the button. Never fails the build.
def _home_cfp_button(folder):
    try:
        with open("../" + folder + "/metadata.yml", encoding="utf-8") as _f:
            _em = yaml.load(_f, Loader=yaml.FullLoader) or {}
    except Exception:
        return ""
    url = str(_em.get("cfp_url") or "").strip()
    if not url or str(_em.get("event_state") or "") == "after":
        return ""
    m = re.match(r"^https?://(www[.])?cfp[.]ninja/e/([^/?#]+)", url)
    if not m or os.environ.get("SKIP_CFP_CHECK"):
        return url
    slug = m.group(2)
    try:
        import json as _json
        import urllib.request
        req = urllib.request.Request("https://cfp.ninja/api/v0/e/%s" % slug, headers={"User-Agent": "Mozilla/5.0"})
        data = _json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "ignore"))
        ev = data.get("data", data) if isinstance(data, dict) else {}
        ev = ev if isinstance(ev, dict) else {}
        status = str(ev.get("cfp_status") or "").lower()
        close_at = str(ev.get("cfp_close_at") or "")
        closed = status in ("closed", "reviewing", "complete")
        if status == "open" and close_at:
            try:
                close_dt = datetime.datetime.fromisoformat(close_at.replace("Z", "+00:00"))
                if close_dt.tzinfo is None:
                    close_dt = close_dt.replace(tzinfo=datetime.timezone.utc)
                closed = datetime.datetime.now(datetime.timezone.utc) >= close_dt
            except ValueError:
                pass
        print("  CFP button %s: %s (status=%s, closes %s)" % (folder, "hidden, CFP closed" if closed else "shown", status or "?", close_at or "?"))
        return "" if closed else url
    except Exception as e:
        if getattr(e, "code", None) == 404:
            print("  CFP button %s: hidden, cfp.ninja does not know %s yet" % (folder, slug))
            return ""
        print("  WARN: could not check cfp.ninja for %s (%s); keeping the CFP button" % (slug, e))
        return url


print(DIVIDER)
print("CFP buttons on the upcoming event cards")
for _ev in (context.get("events") or []):
    _cfp_folder = str(_ev.get("url") or "").strip("./").rstrip("/")
    _ev["cfp_button_url"] = _home_cfp_button(_cfp_folder) if _cfp_folder and os.path.isdir("../" + _cfp_folder) else ""

# ANSWER ENGINES (AEO, Marek 2026-12-12): date and venue on the event cards, the brand sentence, the share-preview
# cities from real events, the family footer line, logo names - all in ../_build/aeo_home.py (same file in all four repos)
import sys as _aeo_sys
_aeo_sys.path.insert(0, "../_build")
import aeo_home as _aeo
_aeo.setup(env, context)

# MAIN PAGES
print(DIVIDER)
pages = ["index.html", "ambassadorship.html"]
print(f"Generating main pages: {pages}")
for page in pages:
    with open(BASE_FOLDER + "/" + page, "w", encoding="utf-8") as f:
        print("Writing out", page)
        template = env.get_template(page)
        _html = template.render(page=page, **context)
        f.write(_html)
        if page == "index.html":
            context["home_sections"] = sections(_html)      # the menu of the small pages leads to these

# CLEAN-URL PAGES — served from /<folder>/, so _base.html's relative asset paths must become root-absolute
print(DIVIDER)
for _page, _folder in (("host.html", "host"), ("ambassadorship.html", "ambassadorship"), ("headshots.html", "headshots")):   # headshots: hidden tool, not in the sitemap
    print(f"Generating clean-url page: {_folder}/index.html")
    os.makedirs(BASE_FOLDER + "/" + _folder, exist_ok=True)
    _html = env.get_template(_page).render(page=_page, **context)
    for _rel, _abs in (('href="assets/', 'href="/assets/'), ('src="assets/', 'src="/assets/'),
                       ('href="./assets/', 'href="/assets/'), ('src="./assets/', 'src="/assets/')):
        _html = _html.replace(_rel, _abs)
    with open(BASE_FOLDER + "/" + _folder + "/index.html", "w", encoding="utf-8") as f:
        print("Writing out", f.name)
        f.write(_html)

# REDIRECTS for renamed event folders (metadata.yml -> redirects: [{from, to}]) + root 404.html
# that applies the same mapping, so old links to talk pages under the old folder keep working.
print(DIVIDER)
_redirects = [r for r in (context.get("redirects") or []) if r.get("from") and r.get("to")]
for _r in _redirects:
    _from = str(_r["from"]).strip("/"); _to = str(_r["to"]).strip("/")
    print(f"Generating redirect: /{_from}/ -> /{_to}/")
    os.makedirs(BASE_FOLDER + "/" + _from, exist_ok=True)
    with open(BASE_FOLDER + "/" + _from + "/index.html", "w", encoding="utf-8") as f:
        f.write(env.get_template("redirect.html").render(**{**context, "from": _from, "to": _to, "to_path": _to + "/"}))
    # One stub per page of the renamed event (talk pages etc.), so every old link answers 200 with a
    # meta refresh + canonical to the new URL - not just a JS hop from 404.html. The root Makefile builds
    # the event folders before home, so ../<to>/static/ is populated at this point in CI.
    _pages = sorted(os.path.basename(_f) for _f in glob.glob("../" + _to + "/static/*.html") if not _f.endswith("index.html"))
    for _page in _pages:
        with open(BASE_FOLDER + "/" + _from + "/" + _page, "w", encoding="utf-8") as f:
            f.write(env.get_template("redirect.html").render(**{**context, "from": _from, "to": _to, "to_path": _to + "/" + _page}))
    print(f"  + {len(_pages)} page stubs under /{_from}/")
with open(BASE_FOLDER + "/404.html", "w", encoding="utf-8") as f:
    print("Writing out 404.html (%d redirect rules)" % len(_redirects))
    f.write(env.get_template("404.html").render(**{**context, "brand_color": "#26986A", "punchline": "This page wandered off to graze.", "redirects": [
        {"from": str(r["from"]).strip("/"), "to": str(r["to"]).strip("/")} for r in _redirects]}))

# /404-index.json (Marek 2026-09-18): what the 404 page may suggest ("Did you mean ...") or, for harmless slips,
# redirect to. Event folders of home/metadata.yml (upcoming first, in list order) + the pages each one built
# (../<folder>/static/*.html - the root Makefile builds events before home) + the public home pages. Hidden pages
# (/status/, onboarding, fasttrack, waitlist, invitation, onboardsponsor) live in sub-folders and are never listed.
import json as _json404
_idx_events, _idx_pages = [], {}
for _upcoming, _key in ((True, "events"), (False, "events_past")):
    for _ev in (context.get(_key) or []):
        _u = str((_ev or {}).get("url") or "")
        if not _u.startswith("./"):
            continue                                         # external link, not a folder of this site
        _f = _u.strip("./").strip("/")
        if not _f or "/" in _f or any(e["folder"] == _f for e in _idx_events):
            continue
        _idx_events.append({"folder": _f, "path": "/" + _f + "/", "name": str(_ev.get("name") or _f),
                            "upcoming": 1 if _upcoming else 0, "order": len(_idx_events)})
        _idx_pages[_f] = sorted(os.path.basename(_p) for _p in glob.glob("../" + _f + "/static/*.html")
                                if os.path.basename(_p).lower() != "index.html")
        if not _idx_pages[_f]:   # a finished event kept from the live site was not built: its page list comes from there
            try:
                with open("../.fp/pages.json", encoding="utf-8") as _rp:
                    _idx_pages[_f] = _json404.load(_rp).get(_f, [])
            except (OSError, ValueError):
                pass
with open(BASE_FOLDER + "/404-index.json", "w", encoding="utf-8") as f:
    _json404.dump({"events": _idx_events, "pages": _idx_pages, "site": ["/", "/host/", "/ambassadorship/"]}, f,
                  ensure_ascii=False, separators=(",", ":"))
print("Writing out 404-index.json (%d event folders, %d pages)" % (len(_idx_events), sum(len(v) for v in _idx_pages.values())))

# /ambassadors.json (Marek 2026-10-31): every ambassador's name, country and headshot (+ its md5, so a changed photo is
# fetched again) for the "Our ambassadors" slide of the hello decks, which shows the ambassadors of ALL the sister brands
# (_event_template/_build/hello.py reads this file from each site). The photos are the site's /ambassadors/ folder.
import hashlib as _hl_amb
_amb_out = []
for _a in context.get("ambassadors") or []:
    _shot = str(_a.get("Headshot") or "").strip()
    if not str(_a.get("Name") or "").strip() or not _shot or not os.path.exists("../ambassadors/" + _shot):
        continue
    with open("../ambassadors/" + _shot, "rb") as _f:
        # job, company, linkedin (2026-11-26): what the site's card shows, for the badge printer's Ambassadors tab
        # (badger snug/app/ambassadors.go). Only a LinkedIn link, never anything else typed into that field.
        _li = str(_a.get("Linkedin") or "").strip()
        _amb_out.append({"name": str(_a["Name"]).strip(), "region": str(_a.get("Event") or "").strip(),
                         "job": str(_a.get("Job") or "").strip(), "company": str(_a.get("Company") or "").strip(),
                         "linkedin": _li if "linkedin.com/" in _li.lower() else "",
                         "headshot": _shot, "md5": _hl_amb.md5(_f.read()).hexdigest()})
with open(BASE_FOLDER + "/ambassadors.json", "w", encoding="utf-8") as f:
    _json404.dump(_amb_out, f, ensure_ascii=False, separators=(",", ":"))
print("Writing out ambassadors.json (%d ambassadors)" % len(_amb_out))

# STATUS PAGE (hidden, /status/): lineup + sponsor progress of every upcoming event.
# Talks: rows of ../<event>/_db/talks.csv with a live status (talk / keynote / workshop, legacy "confirmed"), against 12 slots
# per track (tracks from the event metadata); status "draft" rows are shown next to them ("+ N draft") but never count. Sponsors: the event's sponsors list minus the partner
# categories from ../partners.yaml (a host counts as a sponsor here; only the front page's strips go by front_page_partners). Below the table,
# "Data checks" lists per-event repo problems found by _status_lint (see there). Not in the sitemap.
print(DIVIDER)
_STATUS_BRANDS = [("SREday", "https://sreday.com/status/", "#713660"),
                  ("LLMday", "https://llmday.com/status/", "#26986A"),
                  ("PLATFORMday", "https://platformday.com/status/", "#E2971D")]
_SLOTS_PER_TRACK = 12
# a "before" event at SCHEDULE_AUTO_PCT% or more is built as active: its schedule is published automatically
# (Marek 2026-10-06; same rule in _event_template/_build/generate.py)
SCHEDULE_AUTO_PCT = 70


# talks.csv "status" column (Marek 2026-10-03): talk / keynote / workshop / draft, legacy "confirmed" = talk.
# Same rules as talk_kind() in _event_template/_build/generate.py and live() in ../_build/redflag.py.
_LIVE_KINDS = ("talk", "keynote", "workshop")
# status "noshow" (also "no show" / "no-show", Marek 2026-10-22): the speaker did not turn up and did not tell us. Hidden on
# the site like any other non-live status, listed on the No-shows tab of /status/ (see NO-SHOWS below).
_NOSHOW_RE = re.compile(r"^\s*no[\s_-]*show\b", re.I)


def _talk_kind(status):
    s = str(status or "").strip().lower()
    if re.search(r"\bdraft\b", s):
        return "draft"
    if re.search(r"unconfirm|\bnot\s+(yet\s+)?(confirm|accept|select|attend|coming|speaking|sure)|(?<!not )(declin|reject|cancel|withdr)|no[\s_-]*show", s):
        return None
    if "keynote" in s:
        return "keynote"
    if re.search(r"\bworkshop\b", s):
        return "workshop"
    if "confirmed" in s or re.search(r"\btalk\b", s):
        return "talk"
    return None


def _is_talk(row):
    """= is_talk() in the event generator: an agenda row ("_Coffee Break_") and a name still to be found (empty, TBA) are not counted."""
    name = str(row.get("name") or "").strip()
    return _talk_kind(row.get("status")) in _LIVE_KINDS and bool(name) and not name.startswith("_") \
        and not re.fullmatch(r"\W*(tb[acd]|to be (announced|confirmed))\W*", name, re.I)
# Start / end column (Marek 2026-09-27): an event still in the "before" state this close to its date has no
# published schedule, which stops being normal and becomes a to-do; the cell says so in red instead of "no schedule yet".
_ANNOUNCE_DAYS = 30


# Time-sensitive health: the bar to clear rises as the date approaches (Marek 2026-09-13: more than two
# months out nothing is worse than Neutral; a month out under 50% is Bad and under 25% Critical).
# Each row: (max days to event, critical_below, bad_below, neutral_below, good_below); None = never.
_STATUS_LADDER = [                    # tightened 2026-09-13 (each band took the thresholds of the one below it)
    (13,    50,   70,   85,   100),   # under 14 days: under 50% critical, 50-69 bad, 70-84 neutral, 85-99 good
    (30,    40,   60,   75,   100),   # 14-30 days
    (60,    None, 50,   75,   100),   # 31-60 days: never critical, under 50% bad (Marek 2026-09-14)
    (None,  None, None, 50,   100),   # more than 60 days: never critical, never bad; under 50% neutral, 50-99 good
]


def _status_health(pct, days_left):
    if pct >= 100:
        return ("nailed", "Full!")
    for max_days, crit, bad, neutral, good in _STATUS_LADDER:
        if max_days is None or days_left <= max_days:
            if crit is not None and pct < crit: return ("critical", "Critical")
            if bad is not None and pct < bad:   return ("bad", "Bad")
            if pct < neutral:                   return ("neutral", "Neutral")
            return ("good", "Good")
    return ("neutral", "Neutral")


# Logo stems the tidy-up below cannot guess (fused words, odd casing). Extend when a pill reads wrong.
_STATUS_SPONSOR_NAMES = {"truffleroot": "truffleroot",   # their own lowercase spelling (ex Ultimosoft, rebranded 2026-09)
                         "cockroachlabs": "Cockroach Labs", "hockeystick": "HockeyStick", "bigpanda": "BigPanda", "devit-usa": "DevIT",
                         "aiproductivityhub": "AI Productivity Hub", "misri": "Misri IT Solutions", "prompthub": "PromptHub", "prompt-hub": "PromptHub"}


def _status_sponsor_name(logo):
    """'harness.png' -> 'Harness', 'cockroach-labs.png' -> 'Cockroach Labs'; stems that already carry capitals stay as they are."""
    stem = os.path.splitext(str(logo or "").strip())[0]
    if stem.lower() in _STATUS_SPONSOR_NAMES:
        return _STATUS_SPONSOR_NAMES[stem.lower()]
    if stem == stem.lower():
        stem = re.sub(r"[-_]+", " ", stem).strip()
        stem = stem.upper() if len(stem) <= 3 else stem.title()      # ing -> ING, ibm -> IBM
    return stem


def _status_days_left(start_time):
    try:
        _dt = start_time if isinstance(start_time, datetime.datetime) else datetime.datetime.fromisoformat(str(start_time))
        if _dt.tzinfo is None:
            _dt = _dt.replace(tzinfo=datetime.timezone.utc)
        return (_dt.date() - datetime.datetime.now(datetime.timezone.utc).date()).days
    except Exception:
        return 9999


# CFP column (Marek 2026-09-18): a frog per event that opens its cfp.ninja "manage talks" page,
# https://cfp.ninja/dashboard/events/<numeric id>/proposals. The id comes from the public event API by the slug in
# the event's cfp_url; when it cannot be looked up the frog falls back to the public cfp.ninja page. Never fails the build.
def _status_cfp_manage(cfp_url):
    cfp_url = str(cfp_url or "").strip()
    m = re.search(r"cfp\.ninja/e/([^/?#\s]+)", cfp_url)
    if not m:
        return ("", False)
    if os.environ.get("SKIP_CFP_CHECK"):
        return (cfp_url, False)
    try:
        import json as _json
        import urllib.request
        req = urllib.request.Request("https://cfp.ninja/api/v0/e/%s" % m.group(1), headers={"User-Agent": "Mozilla/5.0"})
        data = _json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "ignore"))
        ev = data.get("data", data) if isinstance(data, dict) else {}
        ev = ev if isinstance(ev, dict) else {}
        _id = int(ev.get("ID") or ev.get("id") or 0)
        if _id > 0:
            return ("https://cfp.ninja/dashboard/events/%d/proposals" % _id, True)
        print("WARN: cfp.ninja returned no event id for %s; the status frog links to the public page" % m.group(1))
    except Exception as e:
        if getattr(e, "code", None) == 404:      # not on cfp.ninja (yet): the public page would 404 too, so show N/A
            print("WARN: cfp.ninja does not know the event %s; no status frog until it is synced" % m.group(1))
            return ("", False)
        print("WARN: could not look up the cfp.ninja event id for %s (%s); the status frog links to the public page" % (m.group(1), e))
    return (cfp_url, False)


# Data checks (Marek 2026-09-13): flag repo problems per event under the table, so the team can fix
# talks.csv / images without opening every page. Deliberately not picky: only things clearly off the
# rails (wrong column, missing file, bad link, out-of-range number, a phrase where a name should be),
# never style. Only rows that render on the site (status confirmed or keynote) are linted, plus the
# event's sponsor logos. Each issue: {sev: error|warn, where, msg}. To add a rule, add an `add(...)`.
_LINT_COLUMNS = ["YouTube", "status", "name", "track", "day", "organization", "photo", "linkedin",
                 "linkedin2", "twitter", "twitter2", "title", "abstract", "description", "bio"]
_LINT_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_LINT_URL = re.compile(r"https?://|www\.", re.I)
_LINT_PLACEHOLDER = re.compile(r"\b(tbd|tba|tbc|lorem ipsum|placeholder|xxx+|test talk|test speaker)\b", re.I)
_LINT_MOJIBAKE = re.compile(chr(0xE2) + chr(0x20AC) + "|" + chr(0xC3) + "[" + chr(0x80) + "-" + chr(0xBF) + "]|" + chr(0xFFFD))  # mojibake markers, built with chr() on purpose
_LINT_MAX_PER_EVENT = 40
_LINT_CORE_COLUMNS = {"status", "name", "track", "day", "organization", "photo", "linkedin", "title", "abstract", "bio"}
_LINT_REPO = os.path.basename(os.path.dirname(os.path.realpath("../.git")))   # sreday / llmday / platformday (checkout dir in CI too); .git is linked into .build/


def _lint_talk_url(folder, row):
    """Same slug as generate_talk_url in the event build, so an issue links to the exact talk page."""
    import string as _string
    url = "{n}{c}{t}".format(
        n=(row.get("name") or "").replace(" ", "_"),
        c=("_" + row["organization"].replace(" ", "_")) if row.get("organization") else "",
        t=("_" + row["title"].replace(",", "_").replace(" ", "_")) if row.get("title") else "")
    url = "".join(ch for ch in url if ch in _string.printable)
    url = re.sub(r"[\W]+", "", url)[:100]
    return "/" + folder + "/" + url + ".html" if url else "/" + folder + "/"


def _lint_image(path):
    """Return (msg, sev) for a headshot / logo file or None when it looks fine."""
    try:
        _size = os.path.getsize(path)
    except OSError:
        return ("file not found in the repo", "error")
    if _size < 1024:
        return ("file is nearly empty (%d bytes), probably a broken upload" % _size, "error")
    try:
        from PIL import Image
        with Image.open(path) as _im:
            _im.verify()
        with Image.open(path) as _im:
            _w, _h = _im.size
            _fmt = (_im.format or "").lower()
    except ImportError:
        return None
    except Exception:
        return ("image can't be decoded, probably corrupt or not an image", "error")
    if _w < 150 or _h < 150:
        return ("image is tiny (%dx%d)" % (_w, _h), "warn")
    if _size > 3 * 1024 * 1024:
        return ("image is heavy (%.1f MB), will slow the page" % (_size / 1048576.0), "warn")
    return (None, (_w, _h))


# finished events live in past/<folder>/ in the repo (the root Makefile's stage step lists them; URLs are unchanged)
try:
    with open("../.past-events", encoding="utf-8") as _pf:
        _PAST_EVENTS = set(_pf.read().split())
except OSError:
    _PAST_EVENTS = set()


def _status_lint(folder, meta, tracks, past=False):
    """past=True: skip structural checks (rooms/tracks, keynote prefix) that only matter before the event."""
    issues = []

    gh = "https://github.com/sreday/%s/blob/main/%s%s/" % (_LINT_REPO, "past/" if folder in _PAST_EVENTS else "", folder)
    url = gh + "metadata.yml"                        # default link: the file on GitHub

    def add(sev, where, msg):
        issues.append({"sev": sev, "where": where, "msg": msg, "url": url})

    days = int(re.sub(r"[^\d]", "", str(meta.get("days") or "1")) or 1)
    rooms = meta.get("rooms") or []
    if not past and isinstance(rooms, list) and rooms and len(rooms) != tracks:
        add("warn", "metadata.yml", "tracks: %d but %d rooms listed" % (tracks, len(rooms)))
    # sponsors: logo must exist (case-sensitive, the build runs on Linux) and carry a link
    url = "/" + folder + "/#sponsors"
    for s in (meta.get("sponsors") or []):
        if not isinstance(s, dict):
            continue
        logo = str(s.get("logo") or "").strip()
        if not logo:
            add("error", "metadata.yml sponsors", "sponsor entry without a logo")
            continue
        if not os.path.isfile("../sponsors/" + logo):
            hit = next((f for f in os.listdir("../sponsors") if f.lower() == logo.lower()), None) if os.path.isdir("../sponsors") else None
            add("error", "sponsor " + logo, "logo not found in sponsors/" + (" (case differs: %s)" % hit if hit else ""))
        else:
            r = _lint_image("../sponsors/" + logo)
            if r and r[0]:
                add(r[1], "sponsor " + logo, r[0])
        url = str(s.get("url") or "").strip()
        if not url:
            add("warn", "sponsor " + logo, "no url")
        elif not url.lower().startswith("http"):
            add("warn", "sponsor " + logo, "url does not start with http: " + url)
    # talks.csv
    url = gh + "_db/talks.csv"
    try:
        with open("../" + folder + "/_db/talks.csv", encoding="utf-8", errors="replace", newline="") as cf:
            rd = csv.DictReader(cf)
            rows = list(rd)
            cols = [c or "" for c in (rd.fieldnames or [])]
    except Exception as e:
        add("error", "talks.csv", "cannot be read: %s" % e)
        return issues
    missing = [c for c in _LINT_COLUMNS if c not in cols]
    extra = [c for c in cols if c and c not in _LINT_COLUMNS]
    for m in list(missing):                       # "YouTubel" for "YouTube": one clear message instead of two
        typo = next((e for e in extra if e.strip().lower().startswith(m.lower()[:5]) or m.lower().startswith(e.strip().lower()[:5])), None)
        if typo:
            add("warn", "talks.csv header", "column '%s' should be '%s'" % (typo, m))
            missing.remove(m); extra.remove(typo)
    if missing:
        add("error" if _LINT_CORE_COLUMNS & set(missing) else "warn", "talks.csv header", "missing columns: " + ", ".join(missing))
    if extra:
        add("warn", "talks.csv header", "unexpected columns: " + ", ".join(extra))
    seen_titles = {}
    track_labels = set()
    for i, row in enumerate(rows, start=2):        # spreadsheet-style line numbers (1 = header)
        g = lambda k: (row.get(k) or "").strip()
        st = g("status").lower()
        kind = _talk_kind(st)
        url = gh + "_db/talks.csv"
        if st and kind is None and not _NOSHOW_RE.match(st):
            add("warn", "row %d" % i, "unknown status '%s' (row stays hidden; use talk, keynote, workshop, draft or noshow)" % g("status")[:40])
        if kind is None:
            continue                                # hidden rows are not linted further
        name = g("name")
        if name.startswith("_"):
            continue                                # "_Registration & Networking": agenda item, not a speaker
        where = "row %d · %s%s" % (i, "draft · " if kind == "draft" else "", name[:40] or "(no name)")
        # row issues link to the talk page itself; a draft has no page yet, so its issues link to talks.csv
        url = _lint_talk_url(folder, row) if kind != "draft" else gh + "_db/talks.csv"
        # emails / urls wandering into the wrong column
        for f in ("name", "organization", "title", "track", "day", "photo", "status"):
            if _LINT_EMAIL.search(row.get(f) or ""):
                add("error", where, "email address in the %s column: %s" % (f, g(f)[:60]))
        for f in ("name", "organization", "title"):
            if _LINT_URL.search(row.get(f) or ""):
                add("warn", where, "URL in the %s column: %s" % (f, g(f)[:60]))
        # name
        if not name:
            add("error", where, "empty name")
        else:
            for part in re.split(r"\s*&\s*|,\s*", name):
                if len(part.split()) > 5 or len(part) > 45:
                    add("warn", where, "name looks like a phrase, not a person: '%s'" % part[:60])
                    break
        # organization
        org = g("organization")
        if org and not re.search(r"[,&]", name) and (len(org.split()) > 8 or len(org) > 60):   # panels list several companies
            add("warn", where, "company looks like a sentence: '%s'" % org[:60])
        # photo
        photo = g("photo")
        if photo:
            r = _lint_image("../speakers/" + photo)
            if r and r[0]:
                msg = r[0]
                if msg.startswith("file not found") and os.path.isdir("../speakers"):
                    hit = next((f for f in os.listdir("../speakers") if f.strip().lower() == photo.lower()), None)
                    if hit and hit != photo:
                        msg += " (near match in speakers/: '%s')" % hit
                add(r[1], where, "headshot '%s': %s" % (photo[:40], msg))
            elif r and r[1] and max(r[1]) > 1.6 * min(r[1]):
                add("warn", where, "headshot '%s' is %dx%d, far from square, will crop badly" % (photo[:40], r[1][0], r[1][1]))
        # links
        for f in ("linkedin", "linkedin2"):
            v = g(f)
            if v and re.match(r"^(www\.)?linkedin\.com/", v, re.I):
                add("error", where, "%s is missing https://, renders as a broken relative link: %s" % (f, v[:60]))
            elif v and not re.match(r"^https?://([\w-]+\.)?linkedin\.com/", v, re.I):
                add("error", where, "%s is not a LinkedIn URL: %s" % (f, v[:60]))
        # title / abstract / bio
        title = g("title")
        if not title:
            add("error", where, "empty title")
        else:
            if len(title) > 200:
                add("warn", where, "title is a paragraph (%d chars), abstract pasted in the title column?" % len(title))
            # status keynote gives the Keynote pill by itself; a "Keynote:" title on another status gets the pill
            # but stays a regular slot in its track (legacy), which is rarely what was meant
            if not past and kind != "keynote" and title.lower().startswith("keynote:"):
                add("warn", where, "title starts with 'Keynote:' but status is '%s' (use status keynote for a plenary keynote; the prefix is no longer needed)" % g("status"))
            # same title twice is fine for one speaker (a workshop over two slots), suspicious for two speakers
            key = re.sub(r"\W+", "", title.lower())
            if key in seen_titles and seen_titles[key][1] != name.lower():
                add("warn", where, "same title as row %d (%s), copy-paste?" % (seen_titles[key][0], seen_titles[key][2][:30]))
            seen_titles.setdefault(key, (i, name.lower(), name))
        abstract = g("abstract")
        if not abstract:
            add("error", where, "empty abstract")
        for f in ("title", "abstract", "bio", "organization", "name"):
            if _LINT_PLACEHOLDER.search(row.get(f) or ""):
                add("warn", where, "placeholder text in %s" % f)
            if _LINT_MOJIBAKE.search(row.get(f) or ""):
                add("warn", where, "encoding artefacts in %s (mojibake)" % f)
        # track is a free label (the schedule groups by it: "1", "day1", "track 2"); day must be a number
        if g("track"):
            track_labels.add(g("track"))
        v = g("day")
        if v and not v.isdigit():
            add("error", where, "day is '%s', expected a number" % v[:20])
        elif v and not past and (int(v) < 1 or int(v) > days):
            add("warn", where, "day %s but metadata.yml says days: %d" % (v, days))
    if not past and len(track_labels) > tracks:
        add("warn", "talks.csv", "%d different track values (%s) but metadata.yml says tracks: %d, the slot count is off" % (len(track_labels), ", ".join(sorted(track_labels)[:6]), tracks))
    issues.sort(key=lambda x: 0 if x["sev"] == "error" else 1)
    return issues


_status_rows = []
for _ev in (context.get("events") or []):
    _folder = str(_ev.get("url") or "").strip("./").rstrip("/")
    if not _folder or not os.path.isdir("../" + _folder):
        continue
    try:
        with open("../" + _folder + "/metadata.yml", encoding="utf-8") as _f:
            _em = yaml.load(_f, Loader=yaml.FullLoader) or {}
    except Exception:
        _em = {}
    _tracks = int(re.sub(r"[^\d]", "", str(_em.get("tracks") or "1")) or 1)
    # 2-day events (Marek 2026-10-20, Campinas 2026: 2 tracks x 2 days): slots are per track per day
    _days = int(re.sub(r"[^\d]", "", str(_em.get("days") or "1")) or 1)
    _confirmed = 0
    _drafts = 0
    try:
        with open("../" + _folder + "/_db/talks.csv", encoding="utf-8", errors="replace") as _cf:
            for _row in csv.DictReader(_cf):
                if _is_talk(_row):
                    _confirmed += 1
                elif _talk_kind(_row.get("status")) == "draft":
                    _drafts += 1
    except Exception:
        pass
    _sponsors = [s for s in (_em.get("sponsors") or []) if isinstance(s, dict)
                 and str(s.get("logo") or "").strip()
                 and str(s.get("logo")).strip().lower() not in _sp_exclude_logos
                 and str(s.get("logo")).strip().lower() not in _sp_hidden]
    # track_offset slots (see the event generate.py) are not talk slots: a negative offset adds slots
    _available = _tracks * _days * _SLOTS_PER_TRACK - sum(int(v or 0) for v in (_em.get("track_offset") or {}).values())
    _pct = round(100.0 * _confirmed / _available) if _available else 0
    _days_left = _status_days_left(_em.get("start_time"))
    # "Current start / end": the time bracket the event page itself renders in its schedule meta line
    # (only when event_state is "active"; the event folders are built before home in the root Makefile).
    _hours = "N/A"
    # auto-published schedule: a "before" event at SCHEDULE_AUTO_PCT% of its slots, with a confirmed venue (no
    # venue_tbc, a venue name in its _templates/venue.html), is built as active
    _state = str(_em.get("event_state") or "")
    if _state == "before" and _pct >= SCHEDULE_AUTO_PCT and not _em.get("venue_tbc"):
        try:
            with open("../" + _folder + "/_templates/venue.html", encoding="utf-8", errors="replace") as _vf:
                _vm = re.search(r"<h4[^>]*>(.*?)</h4>", _vf.read(), re.S | re.I)
            _vname = re.sub(r"<[^>]+>", "", _vm.group(1)).strip() if _vm else ""
        except OSError:
            _vname = ""
        if _vname and not re.search(r"\b(tba|tbc|tbd|to be (confirmed|announced))\b", _vname, re.I):
            _state = "active"
    if _state == "active":
        try:
            with open("../" + _folder + "/static/index.html", encoding="utf-8", errors="replace") as _hf:
                _m = re.search(r'<span class="schedule-meta-item">(\d{1,2}(?::\d{2})?[AP]M\s*-\s*\d{1,2}(?::\d{2})?[AP]M)</span>', _hf.read())
            if _m:
                _hours = _m.group(1)
        except OSError:
            pass
    _key, _label = _status_health(_pct, _days_left)
    _issues = _status_lint(_folder, _em, _tracks)
    _n_err = sum(1 for x in _issues if x["sev"] == "error")
    _cfp, _cfp_direct = _status_cfp_manage(_em.get("cfp_url"))
    _status_rows.append({
        "cfp": _cfp, "cfp_direct": _cfp_direct,
        "issues": _issues[:_LINT_MAX_PER_EVENT], "issues_more": max(0, len(_issues) - _LINT_MAX_PER_EVENT),
        "errors": _n_err, "warnings": len(_issues) - _n_err,
        "name": _ev.get("name") or _folder, "folder": _folder, "url": "/" + _folder + "/",
        "date": str(_em.get("date_string") or ""), "state": _state,
        "tracks": _tracks, "days": _days, "confirmed": _confirmed, "available": _available, "pct": _pct,
        # drafts (Marek 2026-10-03): shown after the confirmed count and as a faded bar segment; never in pct/health
        "drafts": _drafts, "draft_pct": round(100.0 * _drafts / _available) if _available else 0,
        "health": _key, "health_label": _label, "sponsors": len(_sponsors), "days_left": _days_left, "hours": _hours,
        "luma_evt": str(_em.get("luma_evt") or "").strip(), "sponsor_list": _sponsors,   # for the Luma registrations block
        # events not on Luma (Tel Aviv registers on in10t): metadata says free or not, and where registration lives
        "registration_free": _em.get("registration_free"), "in10t_event": str(_em.get("in10t_event") or "").strip(),
        # Sponsors tab (Marek 2026-09-18): the event's sponsors as built (partners already filtered out above)
        # Text pills only (Marek: "pills with text is fine, no need to display logo"); name = logo file stem, tidied
        "sponsor_view": [{"name": _status_sponsor_name(s.get("logo")), "url": str(s.get("url") or "").strip()}
                         for s in _sponsors],
        "expected": int(re.sub(r"[^\d]", "", str(_em.get("attendees") or "0")) or 0),    # "N attendees" as the event page shows it
    })
    print(f"  status: {_ev.get('name')}: {_confirmed}/{_available} talks{' (%d days)' % _days if _days > 1 else ''} + {_drafts} draft ({_pct}%, {_label}, T-{_days_left}d), {len(_sponsors)} sponsors, {_n_err} errors / {len(_issues) - _n_err} warnings, cfp {_cfp or 'n/a'}")
_me = str(context.get("brand_name") or "")

# Past events (Marek 2026-09-13: "can it analyse also past events? excluding 2022-2024 sreday of course"):
# data checks only, no health. Folders from before 2025 are frozen and skipped.
_status_past = []
for _ev in (context.get("events_past") or []):
    _folder = str(_ev.get("url") or "").strip("./").rstrip("/")
    if not _folder or not os.path.isdir("../" + _folder) or not re.match(r"^20(2[5-9]|[3-9]\d)", _folder):
        continue
    try:
        with open("../" + _folder + "/metadata.yml", encoding="utf-8") as _f:
            _em = yaml.load(_f, Loader=yaml.FullLoader) or {}
    except Exception:
        _em = {}
    _tracks = int(re.sub(r"[^\d]", "", str(_em.get("tracks") or "1")) or 1)
    _issues = _status_lint(_folder, _em, _tracks, past=True)
    _n_err = sum(1 for x in _issues if x["sev"] == "error")
    _status_past.append({
        "name": _ev.get("name") or _folder, "folder": _folder, "url": "/" + _folder + "/",
        "date": str(_em.get("date_string") or ""),
        "issues": _issues[:_LINT_MAX_PER_EVENT], "issues_more": max(0, len(_issues) - _LINT_MAX_PER_EVENT),
        "errors": _n_err, "warnings": len(_issues) - _n_err,
    })
# Red flags (Marek 2026-09-21, "Did you just nuke SREday London?"): one push swapping a whole lineup means the wrong
# talks.csv went into the wrong event folder. The rules live in ../_build/redflag.py, also used by hand as a CLI; here every flag that is STILL true becomes a line of the red bar on top
# of /status/ plus the first error of that event's Data checks. Past 2025+ events are watched too: a file uploaded
# into last year's folder is the accident nobody notices. Clears by itself once the lineup is fixed, or when the
# commit id is listed under redflag_ack in home/metadata.yml. Never fails the build.
_redflags = []
try:
    import sys as _sys
    _sys.dont_write_bytecode = True                          # no _build/__pycache__ next to the shared scripts
    _sys.path.insert(0, os.path.abspath("../_build"))
    import redflag as _redflag
    _redflags = _redflag.active_flags(os.path.abspath(".."), [r["folder"] for r in _status_rows + _status_past
                                                              if os.path.isfile("../" + r["folder"] + "/_db/talks.csv")])
except Exception as _e:
    print("  red flags: check failed, skipped (%r)" % (_e,))
print("RED FLAGS: %d" % len(_redflags))
for _rf in _redflags:
    print("  %s (upload %s, %s)" % (_rf["headline"], _rf["sha"][:7], _rf["when"]))
    for r in _status_rows + _status_past:
        if r["folder"] == _rf["folder"]:
            r["issues"].insert(0, {"sev": "error", "where": "lineup", "url": _rf["commit_url"] or _rf["file_url"],
                                   "msg": "RED FLAG: %s (upload %s, %s)" % (_rf["headline"], _rf["sha"][:7], _rf["when"])})
            r["errors"] += 1
_status_past_dirty = [r for r in _status_past if r["issues"]]

# Data checks are part of every build (Marek 2026-09-13): a report in the build log, and on GitHub Actions
# inline annotations (::error/::warning, pointing at the file) plus a job summary with the full list, so a
# push that breaks data is visible in the Actions run without opening /status/. Never fails the build.
print(DIVIDER)
_site_root = next((u.replace("status/", "") for b, u, c in _STATUS_BRANDS if b.lower() == _me.lower()), "https://" + _LINT_REPO + ".com/")
_all_issues = [(r, x) for r in _status_rows for x in r["issues"]]
_n_err_total = sum(1 for r, x in _all_issues if x["sev"] == "error")
print("DATA CHECKS: %d errors, %d warnings across %d events" % (_n_err_total, len(_all_issues) - _n_err_total, len(_status_rows)))
for r in _status_rows:
    if not r["issues"]:
        print("  OK   %s" % r["name"]); continue
    print("  %-4s %s: %d errors, %d warnings" % ("FAIL" if r["errors"] else "WARN", r["name"], r["errors"], r["warnings"]))
    for x in r["issues"]:
        print("       %-5s %s: %s" % (x["sev"], x["where"], x["msg"]))
print("DATA CHECKS, past events (2025+): %d of %d with issues" % (len(_status_past_dirty), len(_status_past)))
for r in _status_past_dirty:
    print("  %-4s %s: %d errors, %d warnings" % ("FAIL" if r["errors"] else "WARN", r["name"], r["errors"], r["warnings"]))
    for x in r["issues"]:
        print("       %-5s %s: %s" % (x["sev"], x["where"], x["msg"]))
if os.environ.get("GITHUB_ACTIONS"):                # annotations for upcoming events only, past ones go to the summary
    _NL, _CR = chr(10), chr(13)
    for r, x in _all_issues:
        _file = r["folder"] + ("/metadata.yml" if x["where"].startswith(("metadata.yml", "sponsor ")) else "/_db/talks.csv")
        _msg = ("%s: %s: %s" % (r["name"], x["where"], x["msg"])).replace("%", "%25").replace(_CR, "%0D").replace(_NL, "%0A")
        print("::%s file=%s,title=Data check::%s" % ("error" if x["sev"] == "error" else "warning", _file, _msg))
    _summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if _summary:
        with open(_summary, "a", encoding="utf-8") as _sf:
            _sf.write("## Data checks: %d errors, %d warnings" % (_n_err_total, len(_all_issues) - _n_err_total) + _NL + _NL)
            for r in _status_rows:
                _badge = ":white_check_mark:" if not r["issues"] else (":x:" if r["errors"] else ":warning:")
                _sf.write("### %s %s" % (_badge, r["name"]) + _NL)
                for x in r["issues"]:
                    _link = x["url"] if x["url"].startswith("http") else _site_root.rstrip("/") + x["url"]
                    _sf.write("- %s [%s](%s): %s" % (":red_circle:" if x["sev"] == "error" else ":large_orange_circle:", x["where"], _link, x["msg"].replace("|", "/")) + _NL)
                if r["issues_more"]:
                    _sf.write("- and %d more" % r["issues_more"] + _NL)
                _sf.write(_NL)
            if _status_past:
                _sf.write("### Past events (2025+): %d of %d with issues" % (len(_status_past_dirty), len(_status_past)) + _NL)
                for r in _status_past_dirty:
                    _sf.write("- **%s**: %d errors, %d warnings" % (r["name"], r["errors"], r["warnings"]) + _NL)
                _sf.write(_NL)
            _sf.write("Full table: %sstatus/" % _site_root + _NL)
# Speakers added in the last 7 days (Marek 2026-09-17): a small calendar on /status/, one pill per day, listing every
# speaker that joined an upcoming event's lineup that day. The only record of *when* a row landed in _db/talks.csv
# is git history, so the build snapshots the CSV before and after every commit in the window and diffs the confirmed
# names (CSV-parsed, never line-diffed: abstracts contain newlines). CI checks out depth 1 and deepens by date
# (git fetch --shallow-since, see .github/workflows/static-build.yml) before building. If a speaker appears,
# disappears and appears again only the latest addition is kept. Anything missing (no git, shallow boundary, odd
# CSV) degrades to a note on the page and a line in the build log, never fails the build.
_ADDED_DAYS = 7                      # shown by default
_ADDED_DAYS_MAX = 30                 # built and rendered, revealed by the "Show last 30 days" toggle (Marek 2026-09-17)
_ADDED_TZ = "Europe/London"          # commits are authored in London time; day buckets follow it
_ADDED_SAME = 0.85                   # difflib ratio at/above which a "new" name is treated as a typo fix of an old one
# Removed speakers (Marek 2026-09-18): red, non-clickable entries. The log must stay perfectly readable, so a speaker who
# leaves and is back (or is added and leaves) within _ADDED_FLAP_DAYS is ignored altogether, only the latest state per
# speaker and event is shown, and only rows that carried FULL info count as a removal. talks.csv history is the only source.
_ADDED_FLAP_DAYS = 2
_REMOVED_FULL = ("name", "organization", "title", "abstract", "photo")   # all filled = a known, fully entered speaker
_REMOVED_MASS = (5, 0.4)             # one commit dropping more than 5 speakers AND over 40% of a lineup = csv accident, not news
                                     # (or 8+ speakers whatever the share, as BIG_REMOVAL in ../_build/redflag.py)


def _status_git(*args, cwd=None):
    """Run git, return stdout, or None on any failure (missing git, bad object, shallow boundary)."""
    import subprocess
    try:
        r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def _status_talks_at(root, commit, path):
    """Confirmed speakers (normalized name -> row) of <path> at <commit>; {} if the file is absent there, None if the
    object cannot be read at all."""
    import io
    if _status_git("cat-file", "-e", commit, cwd=root) is None:
        return None
    text = _status_git("show", "%s:%s" % (commit, path), cwd=root)
    if text is None:
        return {}                                            # file did not exist in that commit
    out = {}
    try:
        for row in csv.DictReader(io.StringIO(text)):
            name = (row.get("name") or "").strip()
            if not name or name.startswith("_") or _talk_kind(row.get("status")) not in _LIVE_KINDS:
                continue                                     # a draft is "added" when it goes live
            out[" ".join(name.casefold().split())] = row
    except Exception:
        return None
    return out


_CO_SPLIT = re.compile(r"\s*&\s*|\s*,\s*")


def _co_people(name):
    """The individual people in a talks.csv name cell: "John X & Andrea X" -> ["John X", "Andrea X"]."""
    return [p for p in (x.strip() for x in _CO_SPLIT.split(str(name or ""))) if p]


def _status_added_log(rows):
    """7 day buckets (oldest -> today) of speakers added to the upcoming events in `rows`, plus an error string and
    a list of warnings. Entries are kind "added", "removed" (full-info speaker gone from the confirmed lineup),
    "moved" (left one event and joined another within the flap window) or "cospeaker" (someone joined an existing
    talk, see below). Latest state of a speaker per event wins."""
    import difflib
    try:
        from zoneinfo import ZoneInfo
        tz, tz_name = ZoneInfo(_ADDED_TZ), _ADDED_TZ
    except Exception:                                        # no tzdata (Windows without the tzdata package): fall back
        tz, tz_name = datetime.timezone.utc, "UTC"
    now = datetime.datetime.now(tz)
    first = now.date() - datetime.timedelta(days=_ADDED_DAYS_MAX - 1)
    scan_from = first - datetime.timedelta(days=_ADDED_FLAP_DAYS)   # so a re-add on day 1 can still cancel its removal
    flap = datetime.timedelta(days=_ADDED_FLAP_DAYS)
    same = lambda a, b: a == b or difflib.SequenceMatcher(None, a, b).ratio() >= _ADDED_SAME
    days = [{"iso": (first + datetime.timedelta(days=i)).isoformat(),
             "label": (first + datetime.timedelta(days=i)).strftime("%A").upper(),
             "date": (first + datetime.timedelta(days=i)).strftime("%d %b").lstrip("0"),
             "today": i == _ADDED_DAYS_MAX - 1, "recent": i >= _ADDED_DAYS_MAX - _ADDED_DAYS,
             "entries": []} for i in range(_ADDED_DAYS_MAX)]
    window = "%s to %s, %s" % (first.strftime("%d %b").lstrip("0"), now.strftime("%d %b %Y").lstrip("0"), tz_name)
    root = (_status_git("rev-parse", "--show-toplevel") or "").strip()
    if not root:
        return days, window, "Git history was not available at build time, so nothing could be listed.", []
    timelines, warnings = {}, []                             # (folder, speaker key) -> [event, ...] oldest first
    for r in rows:
        folder = r["folder"]
        path = folder + "/_db/talks.csv"
        # --follow so a renamed event folder (Redwood City -> San Francisco, 2026-09-12) does not make its whole
        # lineup look new; each record = sha, date, then the file's path at that commit. Newest first from git.
        log = _status_git("log", "--follow", "-n", "400", "--format=%x1e%H%x1f%cI", "--name-only", "--", path, cwd=root)
        if log is None:
            warnings.append("%s: git log failed" % r["name"]); continue
        commits = []
        for rec in log.split("\x1e"):
            lines = [ln.strip() for ln in rec.strip().splitlines() if ln.strip()]
            if len(lines) < 2 or "\x1f" not in lines[0]:
                continue
            sha, when = lines[0].split("\x1f", 1)
            try:
                when_local = datetime.datetime.fromisoformat(when).astimezone(tz)
            except ValueError:
                continue
            commits.append((sha, when_local, lines[-1]))
        commits.reverse()                                    # oldest first so a later addition overwrites an earlier one
        # Red flag swaps (Marek 2026-09-21: "hide the changes that were just fixing the website"): when a commit is a
        # csv accident, neither the wrong lineup it brought in nor the upload that fixes it is news. `carry` keeps the
        # lineup from BEFORE the accident and the following uploads are compared with that, so a wrong file + its fix
        # show nothing at all, and a fix that also carries one genuinely new speaker shows exactly that one.
        carry = None
        for i, (sha, when_local, path_then) in enumerate(commits):
            if when_local.date() < scan_from:
                continue
            after = _status_talks_at(root, sha, path_then)
            if i > 0:                                        # baseline = the previous commit that touched the file
                before = _status_talks_at(root, commits[i - 1][0], commits[i - 1][2])
            else:                                            # oldest known commit: parent (empty if the file was born here)
                before = _status_talks_at(root, sha + "^", path_then)
            if after is None or before is None:
                warnings.append("%s: commit %s skipped, history too shallow or file unreadable" % (r["name"], sha[:7])); continue
            if carry is not None:
                before = carry
            def _entry(kind, key, row):
                # one timeline per person and event, whatever the spelling of the day
                tkey = next((k for (f, k) in timelines if f == folder and same(k, key)), key)
                e = {
                    "kind": kind, "key": tkey, "folder": folder, "name": (row.get("name") or "").strip(),
                    "talk_url": _lint_talk_url(folder, row), "title": (row.get("title") or "").strip(),
                    "organization": (row.get("organization") or "").strip(),
                    "event": r["name"], "event_url": r["url"], "when": when_local,
                    "time": when_local.strftime("%H:%M"), "iso": when_local.isoformat()}
                timelines.setdefault((folder, tkey), []).append(e)
                return e
            added = [(key, row) for key, row in after.items()
                     if not (key in before or any(same(key, k) for k in before))]
            after_titles = {" ".join((x.get("title") or "").casefold().split()) for x in after.values()}
            gone = []
            for key, row in before.items():
                if key in after or any(same(key, k) for k in after):
                    continue                                 # still there, or just respelled
                if not all((row.get(f) or "").strip() for f in _REMOVED_FULL):
                    continue                                 # never fully entered: a placeholder going away is not news
                name = (row.get("name") or "")
                if ("," in name or "&" in name) and " ".join((row.get("title") or "").casefold().split()) in after_titles:
                    continue                                 # panel whose lineup changed, the session itself is still on
                gone.append((key, row))
            # Co-speakers (Marek 2026-09-27): one name cell gaining a person ("John X" -> "John X & Andrea X") is a
            # co-speaker joining an existing talk, not John leaving and a new pair arriving. Where a key that vanished
            # and a key that appeared in the SAME commit hold the same people plus extras, and the talk title still
            # matches, the pair collapses into one "cospeaker" line reading "John X + Andrea X". Matched against
            # `before` rather than `gone`, so it also covers a base row too incomplete to count as a removal.
            _co_title = lambda _row: " ".join((_row.get("title") or "").casefold().split())
            _co_pairs, _co_taken = [], set()
            for _bkey, _brow in before.items():
                if _bkey in after or any(same(_bkey, _k) for _k in after):
                    continue                                 # still there, or just respelled
                _bset = {p.casefold() for p in _co_people(_brow.get("name"))}
                if not _bset:
                    continue
                for _akey, _arow in added:
                    if _akey in _co_taken:
                        continue
                    _aset = {p.casefold() for p in _co_people(_arow.get("name"))}
                    if _bset < _aset and same(_co_title(_brow), _co_title(_arow)):
                        _co_taken.add(_akey)
                        _co_pairs.append((_bkey, _brow, _akey, _arow,
                                          [p for p in _co_people(_arow.get("name")) if p.casefold() not in _bset]))
                        break
            _co_bases = {p[0] for p in _co_pairs}
            added = [(_k, _v) for _k, _v in added if _k not in _co_taken]
            gone = [(_k, _v) for _k, _v in gone if _k not in _co_bases]
            if len(gone) >= 8 or (len(gone) > _REMOVED_MASS[0] and len(gone) > _REMOVED_MASS[1] * max(len(before), 1)):
                warnings.append("%s: commit %s drops %d of %d speakers at once, treated as a csv accident (see the red bar while it is unfixed): its changes and the fix are not listed"
                                % (r["name"], sha[:7], len(gone), len(before)))
                carry = before
                continue
            carry = None
            for key, row in added:
                _entry("added", key, row)
            for key, row in gone:
                _entry("removed", key, row)
            for _bkey, _brow, _akey, _arow, _newcomers in _co_pairs:
                _e = _entry("cospeaker", _akey, _arow)
                _e["name"] = "%s + %s" % ((_brow.get("name") or "").strip(), " + ".join(_newcomers))
                _e["cospeakers"] = _newcomers
    # Resolve each timeline: opposite events within the flap window cancel out (left and came back, or added and
    # pulled, within 2 days = noise), then only the latest surviving state is shown.
    final = []
    for events in timelines.values():
        kept = []
        for ev in sorted(events, key=lambda e: e["when"]):
            if kept and kept[-1]["kind"] != ev["kind"] and ev["when"] - kept[-1]["when"] <= flap:
                kept.pop()
            else:
                kept.append(ev)
        if kept:
            final.append(kept[-1])
    # Same person removed from one event and added to another within the window = one "moved" line, not red news
    for rem in [e for e in final if e["kind"] == "removed"]:
        hit = next((a for a in final if a["kind"] == "added" and a["folder"] != rem["folder"] and same(a["key"], rem["key"])
                    and abs(a["when"] - rem["when"]) <= flap), None)
        if hit:
            hit["kind"], hit["from_event"] = "moved", rem["event"]
            final.remove(rem)
    # A line links to the talk as it stands today, not as it was first typed: a title or organization corrected later
    # moves the talk's page, and what was taken out must not live on in this list (2026-12-17).
    current = {}
    for e in final:
        if e["kind"] == "removed":
            continue
        if e["folder"] not in current:
            current[e["folder"]] = _status_talks_at(root, "HEAD", e["folder"] + "/_db/talks.csv") or {}
        lineup = current[e["folder"]]
        row = lineup.get(e["key"]) or next((r for k, r in lineup.items() if same(k, e["key"])), None)
        if row:
            e["talk_url"] = _lint_talk_url(e["folder"], row)
            e["title"], e["organization"] = (row.get("title") or "").strip(), (row.get("organization") or "").strip()
    by_day = {d["iso"]: d for d in days}
    for e in sorted(final, key=lambda e: e["when"]):
        d = by_day.get(e["when"].date().isoformat())
        if d:
            d["entries"].append(e)
    days.reverse()                                           # today on top: it is a log, the freshest day matters most
    return days, window, "", warnings


_added_days, _added_window, _added_error, _added_warnings = _status_added_log(_status_rows)
print("SPEAKERS ADDED / REMOVED (last %d days, %s): %d added or moved, %d removed" % (
    _ADDED_DAYS_MAX, _added_window, sum(1 for d in _added_days for e in d["entries"] if e["kind"] != "removed"),
    sum(1 for d in _added_days for e in d["entries"] if e["kind"] == "removed")))
for d in _added_days:
    for e in d["entries"]:
        print("  %s %s  %-7s %s -> %s" % (d["iso"], e["time"], e["kind"].upper(), e["name"], e["event"]))
if _added_error:
    print("  " + _added_error)
for w in _added_warnings:
    print("  WARN " + w)

# Luma registrations (Marek 2026-09-17): approved registrations of every upcoming event, split into Paid attendee /
# Freebie / Speaker / Sponsor (his categories). Speaker = registrant name found in the event's talks.csv, Sponsor =
# email domain or "company" answer matching one of the event's sponsors (partners excluded, like the sponsor count),
# Paid = a ticket with a positive net amount, Freebie = the rest. Keys come ONLY from LUMA_API_KEYS (comma-separated,
# one per Luma calendar: a key sees just its own calendar, so every key is tried per event and the first with manage
# access wins). Guests are classified in memory and dropped, only counts survive; a key is never printed. Missing
# keys / access / network -> a note on the page and in the log, never a failed build.
_LUMA_API = os.environ.get("LUMA_API_BASE") or "https://public-api.luma.com"   # override only for local mock testing
_LUMA_KEYS = [k.strip() for k in os.environ.get("LUMA_API_KEYS", "").split(",") if k.strip()]
_LUMA_PAGE = 100                     # the server caps the page size itself; we always follow next_cursor
_LUMA_SAME = 0.85                    # difflib ratio at/above which a registrant name counts as a talks.csv speaker
_LUMA_CATS = (("paid", "Paid attendees"), ("free", "Freebies"), ("speakers", "Speakers"), ("sponsors", "Sponsors"))


_luma_dead = []   # calls that failed every network retry; past 3 Luma is down and further calls fail fast (15-min deploy limit)


def _luma_get(path, params, key):
    """GET on the Luma public API -> (json, None) or (None, reason). One retry after a 429, honouring Retry-After;
    two retries after a timeout / connection error (Hamburg Q4 showed "TimeoutError" on /status/ for a whole day of
    builds while the event was fine and managed - Marek 2026-11-04)."""
    import json as _json, time as _time, urllib.request as _ur, urllib.parse as _up, urllib.error as _ue
    url = _LUMA_API + path + "?" + _up.urlencode(params)
    for attempt in (1, 2, 3):
        # Luma's edge blocks Python's default User-Agent ("blocked access based on your browser's signature",
        # seen 2026-09-17), so identify as a browser.
        req = _ur.Request(url, headers={"x-luma-api-key": key, "accept": "application/json",
                                        "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"})
        try:
            with _ur.urlopen(req, timeout=20 if len(_luma_dead) < 3 else 10) as resp:
                remaining = resp.headers.get("X-RateLimit-Remaining") or ""
                body = _json.loads(resp.read().decode("utf-8"))
            if remaining.isdigit() and int(remaining) < 15:
                _time.sleep(5)                               # stay under 200 req/min per calendar
            return body, None
        except _ue.HTTPError as e:
            if e.code == 429 and attempt < 3:
                wait = e.headers.get("Retry-After") or ""
                _time.sleep(min(60, int(wait)) if wait.isdigit() else 10)
                continue
            msg = ""
            try:                                             # Luma's own explanation ("calendar not on Plus", ...); no key in it
                raw = e.read().decode("utf-8", "replace")
                try:
                    j = _json.loads(raw)
                    msg = str((j.get("message") or j.get("error") or j.get("detail") or raw) if isinstance(j, dict) else raw)
                except ValueError:
                    msg = raw
                msg = " ".join(msg.split())[:160]
            except Exception:
                pass
            return None, "HTTP %d%s" % (e.code, (": " + msg) if msg else "")
        except (TimeoutError, OSError) as e:                 # timeout, reset, DNS: worth another go (URLError is an OSError)
            if attempt < 3 and len(_luma_dead) < 3:
                _time.sleep(5 * attempt)
                continue
            _luma_dead.append(1)
            return None, "%s after %d tries" % (type(e).__name__, attempt)
        except Exception as e:                               # bad JSON etc.: reason only, never the URL/key
            return None, type(e).__name__
    return None, "rate limited"


def _luma_norm(s):
    return " ".join(str(s or "").casefold().split())


def _luma_speaker_names(folder):
    """Normalized confirmed speaker names of the event (panels split into their members)."""
    names = set()
    try:
        with open("../" + folder + "/_db/talks.csv", encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.DictReader(f):
                n = (row.get("name") or "").strip()
                if not n or n.startswith("_") or _talk_kind(row.get("status")) not in _LIVE_KINDS:
                    continue
                for part in re.split(r"\s*(?:&|,|\band\b)\s*", n):
                    if _luma_norm(part):
                        names.add(_luma_norm(part))
    except OSError:
        pass
    return names


def _luma_sponsor_keys(sponsors):
    """(email domains, company stems) of the event's sponsors: harness.io -> {'harness.io'}, {'harness'}."""
    domains, stems = set(), set()
    for s in sponsors or []:
        host = re.sub(r"^https?://", "", str(s.get("url") or "")).split("/")[0].lower().strip()
        host = host[4:] if host.startswith("www.") else host
        if host:
            domains.add(host)
            stems.add(host.split(".")[0])
        stem = os.path.splitext(str(s.get("logo") or ""))[0].lower().strip()
        if stem:
            stems.add(stem)
    return domains, stems


def _luma_answers(guest, pred):
    """Answers of the registration questions whose label satisfies pred (shape is loosely specified: be lenient)."""
    out = []
    for a in guest.get("registration_answers") or []:
        if not isinstance(a, dict):
            continue
        label = _luma_norm(a.get("label") or a.get("question") or a.get("question_text") or "")
        if pred(label):
            out.append(str(a.get("answer") or a.get("value") or ""))
    return out


def _luma_nickname(a, b):
    """Same surname and one first name is a prefix of the other (olu / oluwafemi, mike / michael): a shortened first
    name scores below _LUMA_SAME on the whole string but is the same person (Marek 2026-09-23, London Q3 count)."""
    pa, pb = a.split(), b.split()
    if len(pa) < 2 or len(pb) < 2 or pa[-1] != pb[-1]:
        return False
    fa, fb = pa[0], pb[0]
    return len(fa) >= 3 and len(fb) >= 3 and (fa.startswith(fb) or fb.startswith(fa))


def _luma_classify(guest, speakers, domains, stems):
    """One of paid / free / speakers / sponsors, first match wins in the order speaker, sponsor, paid, free."""
    import difflib
    names = [_luma_norm(guest.get("user_name")),
             _luma_norm("%s %s" % (guest.get("user_first_name") or "", guest.get("user_last_name") or ""))]
    fn = _luma_answers(guest, lambda l: "first" in l and "name" in l)
    ln = _luma_answers(guest, lambda l: "last" in l and "name" in l)
    if fn or ln:
        names.append(_luma_norm("%s %s" % (fn[0] if fn else "", ln[0] if ln else "")))
    for n in [x for x in names if x]:
        if n in speakers or any(difflib.SequenceMatcher(None, n, s).ratio() >= _LUMA_SAME for s in speakers):
            return "speakers"
        if any(_luma_nickname(n, s) for s in speakers):    # "Olu Oshati" registered, "Oluwafemi Oshati" on the site
            return "speakers"
    email = _luma_norm(guest.get("user_email"))
    dom = email.rsplit("@", 1)[-1] if "@" in email else ""
    if dom and any(dom == d or dom.endswith("." + d) for d in domains):
        return "sponsors"
    for c in _luma_answers(guest, lambda l: "company" in l or "organi" in l or "employer" in l):
        c = _luma_norm(c)
        if c and (c in stems or c.replace(" ", "") in stems):
            return "sponsors"
    for t in guest.get("event_tickets") or []:
        amt = t.get("amount") or 0
        if amt > 0 and amt - (t.get("amount_discount") or 0) > 0:
            return "paid"
    return "free"


def _luma_key_check(key, wanted):
    """Diagnostic per key (no secrets in the result): is it valid, and which of this site's events does its
    calendar list? Luma keys see one calendar only, so a valid key that lists none of our events is on the wrong
    calendar. Returns a one-line summary."""
    me, err = _luma_get("/v1/users/get-self", {}, key)
    if me is None:
        return "invalid (%s)" % err
    ids, cursor, pages, shape = set(), None, 0, ""
    after = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    while pages < 5:
        params = {"after": after, "pagination_limit": 50}
        if cursor:
            params["pagination_cursor"] = cursor
        data, err = _luma_get("/v1/calendars/events/list", params, key)
        if data is None:
            return "valid, but listing its calendar failed (%s)" % err
        for e in data.get("entries") or []:
            if not isinstance(e, dict):
                continue
            ev = e.get("event") if isinstance(e.get("event"), dict) else e
            if not shape:                                    # field names only, to learn the (undocumented) shape
                shape = "entry keys %s" % sorted(ev.keys())[:12]
            for k in ("api_id", "id", "event_api_id"):
                if ev.get(k):
                    ids.add(str(ev[k]))
                    break
        pages += 1
        cursor = data.get("next_cursor")
        if not data.get("has_more") or not cursor:
            break
    hit = sorted(i for i in wanted if i in ids)
    return "valid; its calendar lists %d upcoming events, %d of this site's %d%s%s" % (
        len(ids), len(hit), len(wanted), (" (%s)" % ", ".join(hit)) if hit else "", ("; " + shape) if shape and not hit else "")


_luma_key_notes = []


def _luma_registrations(rows):
    """Attach r['luma'] (counts) or r['luma_note'] to every status row. Returns a page-level note or ''."""
    for r in rows:
        r["luma"], r["luma_note"] = None, ""
    if not _LUMA_KEYS:
        return "LUMA_API_KEYS is not set in this build, so Luma registrations are not shown."
    wanted = {r["luma_evt"] for r in rows if r.get("luma_evt")}
    for i, key in enumerate(_LUMA_KEYS):
        _luma_key_notes.append("key %d: %s" % (i + 1, _luma_key_check(key, wanted)))
    now = datetime.datetime.now(datetime.timezone.utc)
    week_ago = now - datetime.timedelta(days=7)
    for r in rows:
        evt = r.get("luma_evt")
        if not evt:
            # an event registering elsewhere (in10t) is not on Luma on purpose: no "create it on Luma" nudge
            r["luma_note"] = "registrations on in10t, not Luma" if r.get("in10t_event") else "no luma_evt in metadata.yml"
            continue
        ev, used, why = None, None, []
        for i, key in enumerate(_LUMA_KEYS):
            data, err = _luma_get("/v1/events/get", {"event_id": evt}, key)
            if data and data.get("access") == "manage":
                ev, used = data, key
                break
            # every key's answer, not just the last: a key that timed out must not hide one that said access=guest
            why.append("key %d: %s" % (i + 1, err or ("access=%s" % (data or {}).get("access"))))
        if ev is None:
            r["luma_note"] = "no key with manage access to this Luma event (%s)" % "; ".join(why)
            continue
        speakers = _luma_speaker_names(r["folder"])
        domains, stems = _luma_sponsor_keys(r.get("sponsor_list"))
        counts = {k: 0 for k, _ in _LUMA_CATS}
        total, last7, cursor, pages = 0, 0, None, 0
        while True:
            params = {"event_id": evt, "approval_status": "approved", "pagination_limit": _LUMA_PAGE}
            if cursor:
                params["pagination_cursor"] = cursor
            data, err = _luma_get("/v1/events/guests/list", params, used)
            if data is None:
                r["luma_note"] = "guest list failed after %d page(s) (%s)" % (pages, err)
                break
            for g in data.get("entries") or []:
                if not isinstance(g, dict):
                    continue
                total += 1
                counts[_luma_classify(g, speakers, domains, stems)] += 1
                ra = str(g.get("registered_at") or "")
                try:
                    if ra and datetime.datetime.fromisoformat(ra.replace("Z", "+00:00")) >= week_ago:
                        last7 += 1
                except ValueError:
                    pass
            pages += 1
            cursor = data.get("next_cursor")
            if not data.get("has_more") or not cursor or pages >= 200:
                break
        if r["luma_note"]:
            continue
        gc = ev.get("guest_counts") or {}
        _n = lambda k: int(((gc.get(k) or {}).get("guests")) or 0)
        _pct = lambda n: (round(100.0 * n / total) if total else 0)
        r["luma"] = {
            "total": total, "approved_api": _n("approved"),   # Luma's own approved count; differs from total = pagination gap
            "checked_in": _n("checked_in"), "pending": _n("pending_approval"), "waitlist": _n("waitlist"),
            "capacity": ev.get("max_capacity"), "spots_left": ev.get("spots_remaining"),
            "open": bool(ev.get("registration_open")), "url": str(ev.get("url") or ""), "last7": last7, "pages": pages,
            "cats": [{"key": k, "label": lbl, "n": counts[k], "pct": _pct(counts[k])} for k, lbl in _LUMA_CATS],
            # Speakers the website lists (Marek 2026-09-19): actual people, co-presented sessions and panels split into
            # their members, somebody with two talks counted once. Shown in () after the registered Speakers count.
            "speakers_expected": len(speakers),
        }
    return ""


_luma_note = _luma_registrations(_status_rows)
# Global progress: registered vs the "attendees" figure every event page advertises (events with Luma data only)
_luma_overall = {"registered": sum(r["luma"]["total"] for r in _status_rows if r["luma"]),
                 "expected": sum(r["expected"] for r in _status_rows if r["luma"] and r["expected"])}
_luma_overall["pct"] = round(100.0 * _luma_overall["registered"] / _luma_overall["expected"]) if _luma_overall["expected"] else 0
for r in _status_rows:
    if r["luma"]:
        r["luma"]["expected_pct"] = round(100.0 * r["luma"]["total"] / r["expected"]) if r["expected"] else None
        # Registrations ring + goal-scaled bar (Marek 2026-09-18): same time-sensitive ladder as the talks above;
        # the stacked bar is drawn against the goal, so the unfilled rest of the track = what is still missing.
        r["luma"]["health"], r["luma"]["health_label"] = (_status_health(r["luma"]["expected_pct"], r["days_left"])
                                                          if r["expected"] else ("neutral", "No goal set"))
        _scale = max(r["expected"], r["luma"]["total"]) or 1
        for _c in r["luma"]["cats"]:
            _c["bar"] = round(100.0 * _c["n"] / _scale, 2)
        r["luma"]["to_go"] = max(r["expected"] - r["luma"]["total"], 0) if r["expected"] else None


# Registration alerts (Marek 2026-09-18): a yellow "!" dot on the corner of an event's registrations card. Several
# conditions can hold at once; only the MOST important one is shown, in Marek's order:
#   1 free      Luma registration is free                       -> "Free event - 50% show up rate"
#   2 freebies  50%+ of the registrants are Freebies            -> "50%+ tickets are freebies"
#   3 speakers  under half of the confirmed speakers registered -> "Finish registering speakers - currently N of M"
#   4 empty     registration health is Bad or Critical          -> "Empty room... time to cook!"
# No condition met = no dot. Free/paid comes from Luma's public embed page, the same probe the event build uses for
# luma_is_free, so it needs no API key; any failure = "paid" (no alert).
_ALERT_FREEBIE_SHARE = 0.5
_ALERT_SPEAKERS_REGISTERED = 0.5     # of the confirmed talks; a share of all registrants would shrink as ticket sales grow
_ALERT_SPEAKERS_MIN_TALKS = 4        # too few confirmed talks = the ratio is noise


def _status_luma_free(evt_id):
    if not evt_id or os.environ.get("SKIP_LUMA_FREE_CHECK"):
        return False
    try:
        import urllib.request
        req = urllib.request.Request("https://luma.com/embed/event/%s/simple" % evt_id, headers={"User-Agent": "Mozilla/5.0"})
        return '"is_free":true' in urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "ignore")
    except Exception as e:
        print("WARN: could not check Luma pricing for %s (%s); no free-event alert" % (evt_id, e))
        return False


for r in _status_rows:
    _alerts = []
    _forced = os.environ.get("STATUS_TEST_FREE_EVENTS", "").split(",")          # local testing only
    if r.get("registration_free") is not None:            # metadata wins, like the event build (luma_is_free)
        r["is_free"] = bool(r["registration_free"])
    else:
        r["is_free"] = bool(r["luma_evt"] and (r["luma_evt"] in _forced or _status_luma_free(r["luma_evt"])))
    if r["is_free"]:
        _alerts.append(("free", "Free event - 50% show up rate"))
        # Free to attend (Marek 2026-09-19): no "Paid attendees" category at all (a stray priced ticket counts as a
        # freebie), and the template puts a grey FREE pill after the event name.
        if r["luma"]:
            _paid = next((c for c in r["luma"]["cats"] if c["key"] == "paid"), None)
            _free = next((c for c in r["luma"]["cats"] if c["key"] == "free"), None)
            if _paid and _free:
                _free["n"] += _paid["n"]
                _free["pct"] = round(100.0 * _free["n"] / r["luma"]["total"]) if r["luma"]["total"] else 0
                _free["bar"] = round(_free["bar"] + _paid["bar"], 2)
                r["luma"]["cats"].remove(_paid)
    if r["luma"]:
        _cat = {c["key"]: c["n"] for c in r["luma"]["cats"]}
        if r["luma"]["total"] and _cat.get("free", 0) >= _ALERT_FREEBIE_SHARE * r["luma"]["total"]:
            _alerts.append(("freebies", "50%+ tickets are freebies"))
        _spk = r["luma"].get("speakers_expected") or r["confirmed"]            # people, not talks
        if r["confirmed"] >= _ALERT_SPEAKERS_MIN_TALKS and _cat.get("speakers", 0) < _ALERT_SPEAKERS_REGISTERED * _spk:
            _alerts.append(("speakers", "Finish registering speakers - currently %d of %d" % (_cat.get("speakers", 0), _spk)))
        if r["luma"]["health"] in ("bad", "critical"):
            _alerts.append(("empty", "Empty room... time to cook!"))
    r["alert"] = {"key": _alerts[0][0], "text": _alerts[0][1]} if _alerts else None
    r["alerts_all"] = [a[0] for a in _alerts]
print("REGISTRATIONS (Luma, approved): %s" % (_luma_note or "%d keys; overall %d registered / %d expected (%d%%)" % (
    len(_LUMA_KEYS), _luma_overall["registered"], _luma_overall["expected"], _luma_overall["pct"])))
for _kn in _luma_key_notes:
    print("  " + _kn)
for r in _status_rows:
    if r["alert"]:
        print("  ALERT %-32s %s (all met: %s)" % (r["name"][:32], r["alert"]["text"], ", ".join(r["alerts_all"])))
for r in _status_rows:
    if r["luma"]:
        print("  %-38s %4d total (%s)  +%d in 7d  %s  Luma says %d approved, %d pending, %d waitlist, %d checked in, %d page(s)" % (
              r["name"][:38], r["luma"]["total"],
              ", ".join("%s %d (%d%%)" % (c["label"].lower(), c["n"], c["pct"]) for c in r["luma"]["cats"]),
              r["luma"]["last7"], ("capacity %s" % r["luma"]["capacity"]) if r["luma"]["capacity"] else "no capacity limit",
              r["luma"]["approved_api"], r["luma"]["pending"], r["luma"]["waitlist"], r["luma"]["checked_in"], r["luma"]["pages"]))
    elif r["luma_note"]:
        print("  %-38s %s" % (r["name"][:38], r["luma_note"]))

# ── WAITLIST (Marek 2026-09-22): speakers who applied after a lineup was full, through the hidden /<event>/waitlist/
# pages -> the "Speaker waitlist" Apps Script -> a Google Sheet. WAITLIST_FEED = that script's exec URL with
# ?list=1&token=... (Actions secret; a local file path also works, for testing). Only this brand's rows, newest
# first. Someone whose LinkedIn slug or name appears in a talks.csv of THIS repo for an event that starts after they
# joined the list counts as placed (hidden on the page by default). Nothing here ever writes to the sheet.
import glob as _wl_glob, csv as _wl_csv, json as _wl_json, re as _wl_re, unicodedata as _wl_ud
_wl_brand = {"sreday": "sreday", "llmday": "llmday", "platformday": "platformday"}.get(_me.lower(), "pec")


def _wl_slug(u):
    m = _wl_re.search(r"linkedin\.com/in/([^/?#]+)", str(u or "").lower())
    return m.group(1).rstrip("/") if m else ""


def _wl_norm(n):
    t = _wl_ud.normalize("NFKD", str(n or "")).encode("ascii", "ignore").decode().lower()
    return _wl_re.sub(r"[^a-z ]", "", t).strip()


def _wl_parse_ts(v):
    try:
        d = datetime.datetime.fromisoformat(str(v or "").strip().replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None


def _wl_events():
    """[(start, name, url, slugs, names)] for every event folder of this repo that has a talks.csv."""
    names_by_folder = {}
    for key in ("events", "events_past"):
        for ev in (context.get(key) or []):
            u = str((ev or {}).get("url") or "")
            if u.startswith("./"):
                names_by_folder[u[2:].rstrip("/")] = str(ev.get("name") or "")
    out = []
    for folder in sorted(_wl_glob.glob("../20*")):
        fname = os.path.basename(folder)
        meta_p, talks_p = os.path.join(folder, "metadata.yml"), os.path.join(folder, "_db", "talks.csv")
        if not (os.path.exists(meta_p) and os.path.exists(talks_p)):
            continue
        try:
            with open(meta_p, encoding="utf-8") as f:
                start = _wl_parse_ts(yaml.load(f, Loader=yaml.FullLoader).get("start_time"))
        except Exception:
            start = None
        if not start:
            continue
        slugs, names = set(), set()
        try:
            with open(talks_p, encoding="utf-8-sig", newline="") as f:
                for r in _wl_csv.DictReader(f):
                    for k in ("linkedin", "linkedin2"):
                        s = _wl_slug(r.get(k))
                        if s:
                            slugs.add(s)
                    for part in _wl_re.split(r"\s*&\s*|\s*,\s*|\s+and\s+", str(r.get("name") or "")):
                        if _wl_norm(part):
                            names.add(_wl_norm(part))
        except Exception:
            continue
        out.append((start, names_by_folder.get(fname) or fname, _site_root + fname + "/", slugs, names))
    return out


def _wl_fetch(src):
    if not src:
        return None, "WAITLIST_FEED is not set in this build, so the waitlist is not shown."
    try:
        if _wl_re.match(r"^https?://", src):
            import urllib.request as _wl_url
            req = _wl_url.Request(src, headers={"User-Agent": "Mozilla/5.0 (status build)"})
            data = None
            for _wl_try in (1, 2, 3):                # Apps Script cold starts can take over 20 s; three tries, a minute each
                try:
                    data = _wl_json.loads(_wl_url.urlopen(req, timeout=60).read().decode("utf-8", "ignore"))
                    break
                except Exception as _wl_e:
                    if _wl_try == 3:
                        raise
                    print("Waitlist feed: attempt %d failed (%s), retrying" % (_wl_try, str(_wl_e)[:60]))
        else:
            with open(src, encoding="utf-8") as f:
                data = _wl_json.load(f)
    except Exception as e:
        return None, "The waitlist feed could not be read in this build (%s)." % (str(e)[:80] or e.__class__.__name__)
    rows = data.get("rows") if isinstance(data, dict) else data
    if not isinstance(rows, list) or (isinstance(data, dict) and data.get("ok") is False):
        return None, "The waitlist feed answered with something unexpected (%s)." % (str(data)[:80])
    return rows, ""


def _wl_rows_for_page():
    raw, note = _wl_fetch(os.environ.get("WAITLIST_FEED", "").strip())
    if raw is None:
        return [], note, 0, 0
    events = _wl_events()
    out = []
    for r in raw:
        if not isinstance(r, dict) or str(r.get("brand") or "").lower() != _wl_brand:
            continue
        ts = _wl_parse_ts(r.get("ts"))
        if not ts:
            continue
        people = [(_wl_slug(r.get("linkedin")), _wl_norm(r.get("name"))), (_wl_slug(r.get("linkedin2")), _wl_norm(r.get("name2")))]
        placed, placed_url = "", ""
        for start, ename, eurl, slugs, names in events:
            if start <= ts:
                continue
            if any((s and s in slugs) or (n and n in names) for s, n in people):
                placed, placed_url = ename, eurl
                break
        slug = _wl_re.sub(r"[^a-z0-9-]", "", str(r.get("slug") or "").lower())
        row = {
            "ts": ts, "when": ts.strftime("%-d %b %Y") if os.name != "nt" else ts.strftime("%d %b %Y").lstrip("0"),
            "name": str(r.get("name") or "").strip(), "linkedin": str(r.get("linkedin") or "").strip(),
            "name2": str(r.get("name2") or "").strip(), "linkedin2": str(r.get("linkedin2") or "").strip(),
            "company": str(r.get("company") or "").strip(), "title": str(r.get("title") or "").strip(),
            "event": str(r.get("event") or "").strip(), "event_url": _site_root + slug + "/" if slug else _site_root,
            "city": str(r.get("city") or "").strip(), "event_date": str(r.get("date") or "").strip(),
            "placed": placed, "placed_url": placed_url,
        }
        row["search"] = " ".join(v for v in (row["name"], row["name2"], row["company"], row["title"], row["event"], row["city"], placed) if v).lower()
        out.append(row)
    out.sort(key=lambda x: x["ts"], reverse=True)
    waiting = sum(1 for x in out if not x["placed"])
    return out, "", waiting, len(out) - waiting


_wl_rows, _wl_note, _wl_waiting, _wl_placed = _wl_rows_for_page()
print("Waitlist: %s" % (_wl_note or "%d waiting, %d placed" % (_wl_waiting, _wl_placed)))
# ── END WAITLIST ─────────────────────────────────────────────────────────────


# ── NO-SHOWS (Marek 2026-10-22): talks.csv rows with the status "noshow" = speakers who did not make it to the conference
# and did not let us know. Not a ban list (the word blacklist is never used): the tab is there so they get a second look
# before we accept them again. Every event of this repo, top level and past/ (the build stages both in ../), newest event
# first; a co-presented row ("A & B") gives one entry per person, paired with linkedin / linkedin2. Name, LinkedIn and
# the event only. Someone listed more than once (same LinkedIn, else same name) gets the count on every entry.
# Before the tag existed: home/_db/noshows.csv (name, linkedin, organization, event, removed, commit), a one-off mined from
# the talks.csv git history on 2026-10-22 - a live speaker whose row was deleted (or set back to draft) on the event day
# (event's local time) or up to 3 days after, never back, not moved to another event, not part of a mass change. Telling
# us the day before or earlier is a cancellation, not a no-show (Marek 2026-10-22). Those entries say
# "removed <date>". New no-shows are tagged in talks.csv; the file is never regenerated.
def _noshow_date(start):
    if not start:
        return ""
    return start.strftime("%-d %b %Y") if os.name != "nt" else start.strftime("%d %b %Y").lstrip("0")


def _noshow_build():
    names_by_folder = {}
    for key in ("events", "events_past"):
        for ev in (context.get(key) or []):
            u = str((ev or {}).get("url") or "")
            if u.startswith("./"):
                names_by_folder[u[2:].rstrip("/")] = str(ev.get("name") or "")
    out, starts = [], {}
    for folder in sorted(_wl_glob.glob("../20*")):
        fname = os.path.basename(folder)
        talks_p = os.path.join(folder, "_db", "talks.csv")
        if not os.path.exists(talks_p):
            continue
        start = None
        try:
            with open(os.path.join(folder, "metadata.yml"), encoding="utf-8") as f:
                start = _wl_parse_ts(yaml.load(f, Loader=yaml.FullLoader).get("start_time"))
        except Exception:
            pass
        starts[fname] = start
        try:
            with open(talks_p, encoding="utf-8-sig", errors="replace", newline="") as f:
                rows = [r for r in _wl_csv.DictReader(line.replace("\0", "") for line in f) if _NOSHOW_RE.match(str(r.get("status") or ""))]
        except Exception:
            continue
        for r in rows:
            parts = [p.strip() for p in _wl_re.split(r"\s*&\s*|\s+and\s+", str(r.get("name") or "")) if p.strip()]
            links = [str(r.get(k) or "").strip() for k in ("linkedin", "linkedin2")]
            for i, name in enumerate(parts):
                li = links[i] if i < len(links) else ""
                if li and not _wl_re.match(r"^https?://", li):
                    li = "https://" + li.lstrip("/")
                out.append({
                    "name": name, "linkedin": li, "organization": str(r.get("organization") or "").strip(),
                    "title": str(r.get("title") or "").strip(),
                    "event": names_by_folder.get(fname) or fname, "event_url": _site_root + fname + "/",
                    "date": _noshow_date(start), "removed": "",
                    "start": start or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc),
                    "key": _wl_slug(li) or _wl_norm(name),
                })
    tagged = {(x["key"], x["event_url"]) for x in out}
    try:
        with open(os.path.join("_db", "noshows.csv"), encoding="utf-8-sig", newline="") as f:
            hist = list(_wl_csv.DictReader(f))
    except OSError:
        hist = []
    for r in hist:
        name, fname = str(r.get("name") or "").strip(), str(r.get("event") or "").strip()
        li = str(r.get("linkedin") or "").strip()
        if li and not _wl_re.match(r"^https?://", li):
            li = "https://" + li.lstrip("/")
        key = _wl_slug(li) or _wl_norm(name)
        if not name or not fname or (key, _site_root + fname + "/") in tagged:
            continue
        removed = _wl_parse_ts(r.get("removed"))
        out.append({
            "name": name, "linkedin": li, "organization": str(r.get("organization") or "").strip(), "title": "",
            "event": names_by_folder.get(fname) or fname, "event_url": _site_root + fname + "/",
            "date": _noshow_date(starts.get(fname)), "removed": _noshow_date(removed),
            "start": starts.get(fname) or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc), "key": key,
        })
    counts = {}
    for x in out:
        counts[x["key"]] = counts.get(x["key"], 0) + 1
    for x in out:
        x["times"] = counts[x["key"]]
        x["search"] = " ".join(v for v in (x["name"], x["organization"], x["event"], x["date"], x["title"]) if v).lower()
    out.sort(key=lambda x: (x["start"], x["name"].lower()), reverse=True)
    return out, len(counts)


_ns_rows, _ns_people = _noshow_build()
print("No-shows: %d entries, %d people" % (len(_ns_rows), _ns_people))
# ── END NO-SHOWS ─────────────────────────────────────────────────────────────


# ── COMMUNITY HEROES (Marek 2026-09-22, reworked 2026-10-03) ──────────────────────────────────────────────────────
# Two measurable tracks per hero, nothing about the conversations between Anna and the hero:
#   Ticket (Luma): a "Community Hero" ticket pending / waitlist = Ticket requested, approved = Ticket granted.
#   Form: the Luma "registration pending" email carries the /<event>/communityhero/ link, so the moment the ticket is
#         requested the hero has received the form; a report from that page (the "Community hero" Apps Script sheet,
#         COMMUNITYHERO_FEED) = All completed!
#   Alert: 24 h after receiving the form with no report, ticket not declined, event still ahead = Sleeping Hero.
# Applicants come from the Luma guest lists of every 2025+ event (past ones too: the tab is the history), reports from
# the sheet; they are matched by the SHA-256 of the email (the script sends email_sha), else by name. The page shows a
# name linked to LinkedIn, the event, the times, the statuses and the done/not-done ticks - nothing else personal:
# no email (nor its hash), company, title, answers, proof links or screenshots reach the template. Every Luma call is
# read-only; a missing key / feed is a note on the tab, never a failed build. The page recomputes the stages from the
# viewer's clock (the build's own stages are the no-JS fallback and the log line).
import hashlib as _hr_hash
from urllib.parse import urlsplit as _hr_split

_HERO_SLEEP_HOURS = 24
# The "Community Hero" ticket type is older than the /communityhero/ form: tracking (statuses, Sleeping Hero) starts
# the day the form flow started (Marek 2026-10-03: "let's start counting heroes from Sep 1 2026"). Older hero tickets
# are listed without statuses in a "Past Community Heroes" drop-down.
_HERO_SINCE = datetime.datetime(2026, 9, 1, tzinfo=datetime.timezone.utc)
_HERO_TICKET_RX = re.compile(r"hero", re.I)          # Luma ticket type "Community Hero" (any wording with "hero")


def _hero_feed_url():
    """The reports come from the SAME deployment the form posts to (home/metadata.yml communityhero_form_url): only the
    token is taken from the COMMUNITYHERO_FEED secret. A secret holding an old deployment's URL (it served v1 without
    the list, 2026-09-28) can no longer hide every report."""
    src = os.environ.get("COMMUNITYHERO_FEED", "").strip()
    form = str(context.get("communityhero_form_url") or "").strip()
    tok = re.search(r"[?&]token=([^&#]+)", src)
    if form.startswith("http") and tok:
        return form.split("?")[0] + "?list=1&token=" + tok.group(1)
    return src


def _hero_linkedin(v):
    """https://www.linkedin.com/in/<slug> from whatever the hero typed ("/in/x", "linkedin.com/in/x", "x"); '' if it
    is not a LinkedIn address."""
    v = str(v or "").strip()
    if not v:
        return ""
    if not re.match(r"^https?://", v, re.I):
        if "linkedin.com" in v.lower():
            v = "https://" + v.lstrip("/")
        elif re.match(r"^/?in/", v, re.I):
            v = "https://www.linkedin.com/" + v.lstrip("/")
        elif re.match(r"^[\w.-]{3,100}$", v):
            v = "https://www.linkedin.com/in/" + v
        else:
            return ""
    host = (_hr_split(v).netloc or "").lower()
    return v if host == "linkedin.com" or host.endswith(".linkedin.com") else ""


def _hero_reports():
    """This brand's form reports: [{slug, name, name_n, linkedin, form_at, email_sha, marks, approved}], note."""
    raw, note = _wl_fetch(_hero_feed_url())
    if raw is None:
        if "forbidden" in note:
            return [], ("The Community hero script refused the list: the token in the COMMUNITYHERO_FEED secret does not match "
                        "COMMUNITYHERO_TOKEN in the script's properties (Apps Script > Project settings > Script properties).")
        return [], note.replace("WAITLIST_FEED", "COMMUNITYHERO_FEED").replace("the waitlist is not shown", "Community hero reports are not shown").replace("waitlist", "Community hero")
    out = []
    for r in raw:
        if not isinstance(r, dict) or str(r.get("brand") or "").lower() != _wl_brand:
            continue
        ts = _wl_parse_ts(r.get("ts"))
        if not ts or ts < _HERO_SINCE:                   # reports before the form flow started are tests
            continue
        out.append({
            "slug": _wl_re.sub(r"[^a-z0-9-]", "", str(r.get("slug") or "").lower()),
            "name": str(r.get("name") or "").strip(), "name_n": _luma_norm(r.get("name")),
            "linkedin": _hero_linkedin(r.get("linkedin")), "form_at": ts,
            "email_sha": str(r.get("email_sha") or "").strip().lower(), "approved": bool(r.get("approved")),
            # done / not done only: the values (links, texts) stay in the report email
            "marks": [{"label": label, "done": bool(str(r.get(key) or "").strip())}
                      for key, label in (("linkedin_post", "LinkedIn"), ("social_post", "Social"), ("community", "Community"),
                                         ("invites", "Invites"), ("other", "Other"))],
        })
    return out, ""


def _hero_events():
    """{slug: (event name, start datetime or None, luma_evt)} for every 2025+ event folder of this repo (the SREday
    2022-2024 archives are never read)."""
    names = {}
    for key in ("events", "events_past"):
        for ev in (context.get(key) or []):
            u = str((ev or {}).get("url") or "")
            if u.startswith("./"):
                names[u[2:].rstrip("/")] = str(ev.get("name") or "")
    out = {}
    for folder in sorted(_wl_glob.glob("../20*")):
        slug = os.path.basename(folder)
        if not re.match(r"^20(2[5-9]|[3-9]\d)-", slug):
            continue
        try:
            with open(os.path.join(folder, "metadata.yml"), encoding="utf-8") as f:
                m = yaml.load(f, Loader=yaml.FullLoader) or {}
        except Exception:
            continue
        # luma_no_api: true - the event ran on someone else's Luma account (not Plus): no key can read it, so it is not
        # asked about (and not listed as "No Luma key with manage access") - Marek 2026-10-09, LLMday Warsaw 2026 Q1
        out[slug] = (names.get(slug) or slug, _wl_parse_ts(m.get("start_time")), "" if m.get("luma_no_api") else str(m.get("luma_evt") or "").strip())
        if m.get("registration_free") or m.get("communityhero_free"):
            _hero_free_meta.add(slug)
    return out


_hero_shape_logged = []
_hero_free_meta = set()       # metadata says free (registration_free / communityhero_free)


def _hero_applicants(events):
    """Guests holding a Community Hero ticket on the events' Luma guest lists (every approval status):
    [{slug, name, name_n, linkedin, requested_at, luma_status, email_sha}], note."""
    if not _LUMA_KEYS:
        return [], "LUMA_API_KEYS is not set in this build, so Community Hero tickets cannot be read from Luma."
    out, missing = [], []
    # a finished event's hero tickets no longer change (Marek 2026-10-09: deploys under 5 minutes): its rows - only what
    # /status/ shows, already public there - are kept in the build cache and read back on every push; the daily
    # scheduled build fetches them from Luma again. Upcoming events are always read live.
    import json as _hc_json
    _hc_dir = os.path.join("..", ".cache", "luma-heroes")
    _hc_now = datetime.datetime.now(datetime.timezone.utc)
    _hc_fresh = os.environ.get("GITHUB_EVENT_NAME") == "schedule"
    for slug, (_name, _start, evt) in sorted(events.items()):
        if not evt:
            continue
        _hc_past = bool(_start and _start < _hc_now - datetime.timedelta(days=2))
        _hc_file = os.path.join(_hc_dir, "%s-%s.json" % (slug, re.sub(r"[^A-Za-z0-9]", "", evt)))
        if _hc_past and not _hc_fresh and os.path.exists(_hc_file):
            try:
                with open(_hc_file, encoding="utf-8") as f:
                    _rows = _hc_json.load(f)
                for _r in _rows:
                    _r["requested_at"] = _wl_parse_ts(_r.get("requested_at"))
                out.extend(_rows)
                continue
            except Exception as _e:
                print("Community heroes: %s cache unreadable (%s), reading Luma" % (slug, _e))
        _hc_mark, _hc_ok = len(out), True
        key = None
        for k in _LUMA_KEYS:
            data, _err = _luma_get("/v1/events/get", {"event_id": evt}, k)
            if data and data.get("access") == "manage":
                key = k
                break
        if not key:
            missing.append(slug)
            continue
        cursor, pages, seen = None, 0, {}
        while True:
            params = {"event_id": evt, "pagination_limit": _LUMA_PAGE}
            if cursor:
                params["pagination_cursor"] = cursor
            data, err = _luma_get("/v1/events/guests/list", params, key)
            if data is None:
                print("Community heroes: %s guest list failed after %d page(s) (%s)" % (slug, pages, err))
                _hc_ok = False
                break
            for g in data.get("entries") or []:
                if not isinstance(g, dict):
                    continue
                g = g.get("guest") if isinstance(g.get("guest"), dict) else g
                tickets = [t for t in (g.get("event_tickets") or []) if isinstance(t, dict)]
                if not _hero_shape_logged:                   # field names only, never values: confirms the API shape
                    _hero_shape_logged.append(1)
                    print("Community heroes: Luma guest fields %s; ticket fields %s" % (
                        sorted(g.keys())[:20], sorted(tickets[0].keys()) if tickets else "-"))
                tnames = [str(t.get("name") or "") for t in tickets] + [str((g.get("event_ticket") or {}).get("name") or ""),
                                                                        str(g.get("ticket_type_name") or "")]
                if not any(_HERO_TICKET_RX.search(n) for n in tnames):
                    continue
                _req = _wl_parse_ts(g.get("registered_at") or g.get("created_at"))
                _k = "%s/%s" % (next((n for n in tnames if _HERO_TICKET_RX.search(n)), ""), g.get("approval_status"))
                seen[_k] = seen.get(_k, 0) + 1
                name = str(g.get("user_name") or "").strip() or " ".join(
                    x for x in (str(g.get("user_first_name") or "").strip(), str(g.get("user_last_name") or "").strip()) if x)
                linkedin = ""
                for a in g.get("registration_answers") or []:
                    if isinstance(a, dict) and ("linkedin" in _luma_norm(a.get("label")) or str(a.get("question_type") or "").lower() == "linkedin"):
                        linkedin = _hero_linkedin(a.get("value") if a.get("value") is not None else a.get("answer"))
                        if linkedin:
                            break
                email = str(g.get("user_email") or g.get("email") or "").strip().lower()
                out.append({
                    "slug": slug, "name": name, "name_n": _luma_norm(name), "linkedin": linkedin,
                    "requested_at": _req,
                    "luma_status": str(g.get("approval_status") or "pending_approval"),
                    "email_sha": _hr_hash.sha256(email.encode("utf-8")).hexdigest() if email else "",
                })
            pages += 1
            cursor = data.get("next_cursor")
            if not data.get("has_more") or not cursor or pages >= 200:
                break
        if _hc_past and _hc_ok:
            try:
                os.makedirs(_hc_dir, exist_ok=True)
                with open(_hc_file, "w", encoding="utf-8") as f:
                    _hc_json.dump([dict(_r, requested_at=_r["requested_at"].isoformat() if _r.get("requested_at") else None)
                                   for _r in out[_hc_mark:]], f)
            except Exception as _e:
                print("Community heroes: %s not cached (%s)" % (slug, _e))
        if seen:                                             # ticket names + statuses only: no personal data
            print("Community heroes: %s: %s" % (slug, ", ".join("%s x%d" % kv for kv in sorted(seen.items()))))
    note = ("No Luma key with manage access to: %s." % ", ".join(missing)) if missing else ""
    return out, note


def _hero_stage(form_at, ticket, start, requested_at, now):
    if form_at:
        return "completed"
    if ticket == "declined":
        return "declined"
    if start and start < now:
        return "over"
    if requested_at and now - requested_at >= datetime.timedelta(hours=_HERO_SLEEP_HOURS):
        return "sleeping"
    return "waiting"


def _hero_speakers():
    """(LinkedIn slugs, normalized names) of everyone with a live talk (talk / keynote / workshop) in any 2025+ event of
    this repo: a hero who became a speaker leaves the hero lists (Marek 2026-10-03)."""
    slugs, names = set(), set()
    for folder in sorted(_wl_glob.glob("../20*")):
        if not re.match(r"^20(2[5-9]|[3-9]\d)-", os.path.basename(folder)):
            continue
        try:
            with open(os.path.join(folder, "_db", "talks.csv"), encoding="utf-8-sig", errors="replace", newline="") as f:
                for r in _wl_csv.DictReader(f):
                    n = str(r.get("name") or "").strip()
                    if not n or n.startswith("_") or _talk_kind(r.get("status")) not in _LIVE_KINDS:
                        continue
                    for k in ("linkedin", "linkedin2"):
                        if _wl_slug(r.get(k)):
                            slugs.add(_wl_slug(r.get(k)))
                    for part in _wl_re.split(r"\s*&\s*|\s*,\s*|\s+and\s+", n):
                        if _luma_norm(part):
                            names.add(_luma_norm(part))
        except OSError:
            continue
    return slugs, names


def _hero_build():
    """(rows, past, fallen, note, counts). rows = heroes since _HERO_SINCE with ticket/form statuses; past = earlier
    hero tickets, no statuses; fallen = declined tickets. One entry per person (the freshest), speakers left out.
    Nothing personal beyond name + LinkedIn reaches the template."""
    events = _hero_events()
    reports, rep_note = _hero_reports()
    try:
        apps, app_note = _hero_applicants(events)
    except Exception as e:                                   # never break the status build over Luma
        apps, app_note = [], "Luma could not be read for Community Hero tickets (%s)." % e.__class__.__name__
    # free events have no Community Hero programme (Marek 2026-10-03): their hero tickets and reports are left out.
    # Free = metadata flag, else Luma's public event page (the same probe as the FREE pill on /status/), only for
    # events that actually have hero entries
    free = {slug for slug in {x["slug"] for x in apps + reports}
            if slug in _hero_free_meta or _status_luma_free(events.get(slug, ("", None, ""))[2])}
    n_free = sum(1 for a in apps if a["slug"] in free)
    apps = [a for a in apps if a["slug"] not in free]
    reports = [r for r in reports if r["slug"] not in free]
    now = datetime.datetime.now(datetime.timezone.utc)
    far = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
    iso = lambda d: d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else ""

    # a hero who became a speaker is no longer a hero
    sp_slugs, sp_names = _hero_speakers()
    is_speaker = lambda name_n, li: bool((_wl_slug(li) and _wl_slug(li) in sp_slugs) or (name_n and (
        name_n in sp_names or any(_luma_nickname(name_n, s) for s in sp_names))))
    n_speakers = sum(1 for a in apps if is_speaker(a["name_n"], a["linkedin"]))
    apps = [a for a in apps if not is_speaker(a["name_n"], a["linkedin"])]
    reports = [r for r in reports if not is_speaker(r["name_n"], r["linkedin"])]

    # repeated people: only the freshest hero ticket counts (same email, else same LinkedIn, else same name)
    def person(x):
        return ("e:" + x["email_sha"]) if x.get("email_sha") else (("l:" + _wl_slug(x["linkedin"])) if _wl_slug(x.get("linkedin")) else "n:" + x["name_n"])
    freshest = {}
    for a in apps:
        k = person(a)
        if k not in freshest or (a["requested_at"] or far) > (freshest[k]["requested_at"] or far):
            freshest[k] = a
    apps = list(freshest.values())

    used, rows, past, fallen = set(), [], [], []

    def match(a):
        cands = [i for i, r in enumerate(reports) if i not in used and r["slug"] == a["slug"]]
        for i in cands:
            if a["email_sha"] and reports[i]["email_sha"] == a["email_sha"]:
                return i
        for test in (lambda r: r["name_n"] and r["name_n"] == a["name_n"],
                     lambda r: r["name_n"] and a["name_n"] and _luma_nickname(r["name_n"], a["name_n"])):
            hits = [i for i in cands if test(reports[i])]
            if len(hits) == 1:
                return hits[0]
        return None

    def plain(a):                                            # past / fallen entries: no statuses
        ev_name = events.get(a["slug"], (a["slug"], None, ""))[0]
        return {"name": a["name"] or "(no name)", "linkedin": a["linkedin"], "event": ev_name,
                "event_url": _site_root + a["slug"] + "/", "requested_at": iso(a["requested_at"]),
                "requested_label": a["requested_at"].strftime("%d %b %Y").lstrip("0") if a["requested_at"] else "",
                "_t": a["requested_at"] or far}

    def row(slug, name, linkedin, requested_at, ticket, rep):
        ev_name, start, _evt = events.get(slug, (slug, None, ""))
        form_at = rep["form_at"] if rep else None
        stage = _hero_stage(form_at, ticket, start, requested_at, now)
        return {
            "name": name or "(no name)", "linkedin": linkedin, "event": ev_name, "slug": slug,
            "event_url": _site_root + slug + "/", "form_url": _site_root + slug + "/communityhero/",
            "requested_at": iso(requested_at), "form_at": iso(form_at), "event_start": iso(start),
            "requested_label": requested_at.strftime("%d %b %Y %H:%M UTC").lstrip("0") if requested_at else "",
            "form_label": form_at.strftime("%d %b %Y %H:%M UTC").lstrip("0") if form_at else "",
            "ticket": ticket, "stage": stage, "marks": rep["marks"] if rep else [],
            "search": " ".join(x for x in (name, ev_name, ticket, stage) if x).lower(),
            "_sort": (requested_at or form_at or now),
        }

    for a in apps:
        if a["luma_status"] == "declined":
            fallen.append(plain(a))                          # fallen heroes: ticket rejected (any date)
            continue
        if not a["requested_at"] or a["requested_at"] < _HERO_SINCE:
            past.append(plain(a))                            # before the form flow: listed, no statuses
            continue
        i = match(a)
        rep = reports[i] if i is not None else None
        if i is not None:
            used.add(i)
        ticket = "granted" if a["luma_status"] == "approved" else "requested"
        rows.append(row(a["slug"], a["name"], a["linkedin"] or (rep or {}).get("linkedin", ""), a["requested_at"], ticket, rep))
    for i, r in enumerate(reports):                          # a report without a hero ticket (other ticket, or a test)
        if i not in used:
            rows.append(row(r["slug"], r["name"], r["linkedin"], None, "granted" if r["approved"] else "none", r))
    band = {"sleeping": 0, "waiting": 1, "completed": 2, "declined": 3, "over": 3}
    rows.sort(key=lambda x: (band[x["stage"]],
                             -_wl_parse_ts(x["form_at"]).timestamp() if x["stage"] == "completed" else
                             (x["_sort"].timestamp() if x["stage"] in ("sleeping", "waiting") else -(x["_sort"] or far).timestamp())))
    for lst in (past, fallen):
        lst.sort(key=lambda x: x["_t"], reverse=True)        # newest first
    for x in rows + past + fallen:
        x.pop("_sort", None)
        x.pop("_t", None)
    counts = {k: sum(1 for x in rows if x["stage"] == k) for k in band}
    counts["requested"] = sum(1 for x in rows if x["ticket"] in ("requested", "granted"))
    counts["granted"] = sum(1 for x in rows if x["ticket"] == "granted")
    counts.update(past=len(past), fallen=len(fallen), speakers=n_speakers, free=n_free, free_events=len(free))
    note = " ".join(n for n in (rep_note, app_note) if n)
    return rows, past, fallen, note, counts


try:
    _hero_rows, _hero_past, _hero_fallen, _hero_note, _hero_counts = _hero_build()
except Exception as _hb_e:                                   # the status page must build no matter what
    _hero_rows, _hero_past, _hero_fallen, _hero_note, _hero_counts = [], [], [], "Community heroes could not be built (%s)." % _hb_e.__class__.__name__, {}
print("Community heroes: %d requested · %d granted · %d all completed · %d sleeping | %d past (before %s) · %d fallen · %d became speakers · %d on free events left out%s" % (
    _hero_counts.get("requested", 0), _hero_counts.get("granted", 0), _hero_counts.get("completed", 0),
    _hero_counts.get("sleeping", 0), _hero_counts.get("past", 0), _HERO_SINCE.strftime("%d %b %Y").lstrip("0"),
    _hero_counts.get("fallen", 0), _hero_counts.get("speakers", 0), _hero_counts.get("free", 0), (" | " + _hero_note) if _hero_note else ""))
# ── END COMMUNITY HEROES ─────────────────────────────────────────────────────

os.makedirs(BASE_FOLDER + "/status", exist_ok=True)
# redflags.json: the same flags as the red bar. The "Red flag alert" Gmail script (llmday/_build/redflag-alert.gs)
# reads it every 10 minutes and emails "Did you just nuke <event>?" once per flag. No secrets, no webhook.
import json as _rf_json
with open(BASE_FOLDER + "/status/redflags.json", "w", encoding="utf-8") as f:
    _rf_json.dump({"built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "flags": _redflags},
                  f, ensure_ascii=False, indent=1)
_status_html = env.get_template("status.html").render(
        status_rows=_status_rows, status_slots=_SLOTS_PER_TRACK, status_announce_days=_ANNOUNCE_DAYS, status_past=_status_past, status_past_dirty=_status_past_dirty,
        status_added_days=_added_days, status_added_n=_ADDED_DAYS, status_added_max=_ADDED_DAYS_MAX, status_flap_days=_ADDED_FLAP_DAYS, status_added_window=_added_window, status_added_tz=_added_window.rsplit(", ", 1)[-1],
        status_redflags=_redflags, status_added_error=_added_error, status_added_warnings=_added_warnings, status_luma_note=_luma_note, status_luma_keys=_luma_key_notes, status_waitlist=_wl_rows, status_waitlist_note=_wl_note, status_waitlist_waiting=_wl_waiting, status_waitlist_placed=_wl_placed, status_noshows=_ns_rows, status_noshow_people=_ns_people, status_heroes=_hero_rows, status_heroes_note=_hero_note, status_hero_counts=_hero_counts, status_hero_past=_hero_past, status_hero_fallen=_hero_fallen, hero_sleep_hours=_HERO_SLEEP_HOURS,
        status_luma_overall=_luma_overall, status_generated_iso=datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        status_color=next((c for b, u, c in _STATUS_BRANDS if b.lower() == _me.lower()), "#333"),
        status_sisters=[{"name": b, "url": u, "color": c} for b, u, c in _STATUS_BRANDS if b.lower() != _me.lower()],
        status_generated=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        **context)
# privacy guard (Marek 2026-10-03): hero rows may only carry name + LinkedIn + event/times/statuses
_pg_sec = _status_html[_status_html.find('<section class="heroes">'):]
_pg_sec = _pg_sec[:_pg_sec.find("</section>")]
if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+|email_sha|[0-9a-f]{64}", _pg_sec):
    print("WARNING: PRIVACY - the Heroes tab contains an email address or hash; fix home/_build/generate.py before shipping")

# ── THE PAGE LIVES BEHIND THE TEAM SIGN-IN (2026-12-23) ──────────────────────────────────────────────────────
# It lists waitlisted speakers, community heroes and no-shows by name, so it is no longer part of the public
# site. The build hands the page to Badger, which shows it at scan.sreday.com/status/<brand> behind the team
# sign-in; the site's own /status/ is a signpost that sends the browser there, so bookmarks keep working.
#   STATUS_PUSH_KEY set (a repo secret)          the page is sent, the site gets the signpost
#   on GitHub without the key, or sending fails  the site still gets only the signpost; the build log says why
#                                                and the build goes on (Badger keeps the page of the build before)
#   on a computer without the key                the full page is written to static/status/ as before, for previews
_STATUS_HOME = (os.environ.get("STATUS_HOME") or "https://scan.sreday.com/status/").rstrip("/") + "/"
_STATUS_KEY = (os.environ.get("STATUS_PUSH_KEY") or "").strip()
_status_slug = _me.lower()


def _status_for_badger(html):
    """The page as Badger shows it. On scan.sreday.com a link like "/2027-london-q1/" would lead nowhere, so links
    and pictures that start at the site's root get the site's address, and the sister buttons lead to the sisters'
    pages behind the same sign-in. Links inside the page (#regs, #speakers ...) stay as they are."""
    html = re.sub(r"""(\s(?:href|src|action|poster)\s*=\s*["'])/(?!/)""", lambda m: m.group(1) + _site_root, html)
    for _b, _u, _c in _STATUS_BRANDS:
        html = html.replace('"%s"' % _u, '"%s%s"' % (_STATUS_HOME, _b.lower()))
    return html


def _status_send(html, slug):
    """Hands the page to Badger. Returns "" when it is there, else a short reason: an HTTP code or the kind of
    error, never a name from the page and never the key."""
    import time as _st_time, urllib.request as _st_req, urllib.error as _st_err
    why = ""
    for _st_try in (1, 2, 3):
        try:
            req = _st_req.Request(_STATUS_HOME + "push/" + slug, data=html.encode("utf-8"), method="PUT", headers={
                "X-Status-Key": _STATUS_KEY, "Content-Type": "text/html; charset=utf-8", "User-Agent": "site-build"})
            with _st_req.urlopen(req, timeout=20) as resp:
                if resp.status in (200, 204):
                    return ""
                why = "HTTP %d" % resp.status
        except _st_err.HTTPError as e:
            why = "HTTP %d" % e.code
            if e.code < 500 and e.code != 429:               # refused (key, size, brand): trying again changes nothing
                return why
        except Exception as e:                                # the build never fails over this page
            why = e.__class__.__name__
        if _st_try < 3:
            _st_time.sleep(8 * _st_try)                       # Badger is back within seconds when it is being deployed
    return why


def _status_signpost():
    """The public /status/: no list, only the way to the page behind the sign-in. A tab in the address (#speakers)
    is carried over."""
    to = _STATUS_HOME + _status_slug
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<title>%(name)s status</title>\n'
            '<script>location.replace("%(to)s" + location.hash)</script>\n'
            '<meta http-equiv="refresh" content="0; url=%(to)s">\n'
            '<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px;'
            'box-sizing:border-box;font:400 16px/1.6 Roboto,Arial,sans-serif;color:#555;background:#fff;text-align:center}'
            'a{display:block;color:%(color)s;font-weight:700;font-size:20px;text-decoration:none}</style>\n'
            '</head>\n<body>\n<p><a href="%(to)s">%(name)s status</a>behind the team sign-in</p>\n'
            '</body>\n</html>\n') % {"name": _me, "to": to,
                                     "color": next((c for b, u, c in _STATUS_BRANDS if b.lower() == _status_slug), "#333")}


_status_public = _status_signpost()
if _STATUS_KEY:
    _status_why = _status_send(_status_for_badger(_status_html), _status_slug)
    if _status_why:
        print("Status page: NOT sent to the team pages (%s); they keep the page of the build before" % _status_why)
        if os.environ.get("GITHUB_ACTIONS"):
            print("::warning title=Status page not sent::The team's status page was not updated (%s). The public /status/ is the signpost either way." % _status_why)
    else:
        print("Status page: sent to the team pages (%s%s)" % (_STATUS_HOME, _status_slug))
elif os.environ.get("GITHUB_ACTIONS"):
    print("Status page: not sent, this job has no STATUS_PUSH_KEY; the team pages keep the page of the build before")
else:
    _status_public = _status_html                           # a computer without the key: the full page, for previews
    print("Status page: written in full for a local preview (no STATUS_PUSH_KEY); on GitHub only the signpost is published")
with open(BASE_FOLDER + "/status/index.html", "w", encoding="utf-8") as f:
    f.write(_status_public)
print("Writing out status/index.html (hidden, not in sitemap)")

# DECK DUMP (hidden, /deckdump/ - Marek 2026-10-30): speakers upload their latest slides before the conference. The page
# lists this brand's upcoming events and every finished 2026+ event for 12 months after its end (late uploads, Marek
# 2026-11-27: "allow deck dump to pick any event 2026+, then wipe the deck dump option when each event is 12 months
# old"; was the 3 most recent since 2026-10-31), each with its lineup (live
# talks only, one entry per talk page). The key is the talk page's file name (generate_talk_url in the event build,
# ported below - keep them identical), so the deck lands on exactly that page. Backend: "Deck dump" Apps Script
# (llmday/_build/deckdump-form.gs, deckdump_form_url in metadata.yml); the decks reach the talk pages through
# _build/deckdump_pull.py the day after the event.
import string as _dd_string, json as _dd_json
DECKDUMP_LATE_DAYS = 365   # a finished event stays listed this long after its end; = LATE_DAYS in _build/deckdump_pull.py
DECKDUMP_FIRST_YEAR = "2026"
_DD_BRAND_KEYS = {"SREday": "sreday", "LLMday": "llmday", "PLATFORMday": "platformday", "Prompt Engineering Conference": "pec"}


def _dd_talk_url(talk):                                       # = generate_talk_url in _event_template/_build/generate.py
    url = "{name1}{name2}{company}{title}".format(
        name1=talk.get("name", "").replace(" ", "_"),
        name2=("_" + talk.get("co-speaker", "").replace(" ", "_")) if talk.get("co-speaker") else "",
        company=("_" + talk.get("organization", "").replace(" ", "_")) if talk.get("organization") else "",
        title=("_" + talk.get("title", "").replace(",", "_").replace(" ", "_")) if talk.get("title") else "",
    )
    url = ''.join(filter(lambda x: x in _dd_string.printable, url))
    url = re.sub('[\\W]+', '', url)
    return url[:100]


_dd_events = []
_dd_now = datetime.datetime.now(datetime.timezone.utc)
for _ev in (context.get("events") or []) + (context.get("events_past") or []):
    _folder = str((_ev or {}).get("url") or "").strip("./").rstrip("/")
    _dir = "../" + _folder if os.path.isdir("../" + _folder) else "../past/" + _folder   # finished events move to past/
    if not _folder or not os.path.isdir(_dir):
        continue
    try:
        with open(_dir + "/metadata.yml", encoding="utf-8") as _f:
            _em = yaml.load(_f, Loader=yaml.FullLoader) or {}
        _start = datetime.datetime.fromisoformat(str(_em.get("start_time") or ""))
    except Exception:
        continue
    _tz = _start.tzinfo or datetime.timezone.utc
    _ends = datetime.datetime.combine(_start.date() + datetime.timedelta(days=max(1, int(_em.get("days") or 1))), datetime.time(0, 0), _tz)
    _talks, _seen = [], set()
    try:
        with open(_dir + "/_db/talks.csv", encoding="utf-8", errors="replace") as _cf:
            for _row in csv.DictReader(_cf):
                if not _is_talk(_row):                        # a coffee break brings no slides, and has no page for them to land on
                    continue
                _key = _dd_talk_url(_row)
                if _key in _seen:                             # longer sessions: one row per slot, one talk page
                    continue
                _seen.add(_key)
                _title = re.sub(r"^\s*keynote\s*:\s*", "", str(_row.get("title") or ""), flags=re.I).strip()
                _talks.append({"k": _key, "n": str(_row.get("name")).strip(), "t": _title})
    except OSError:
        pass
    if not _talks:
        continue
    _talks.sort(key=lambda t: t["n"].lower())
    _dd_events.append({"folder": _folder, "event_name": str(_ev.get("name") or _folder), "date": str(_em.get("date_string") or ""), "past": _dd_now >= _ends, "ends": _ends.isoformat(),
                       "city": str(_em.get("city_name") or ""), "start": _start.isoformat(), "talks": _talks})
_dd_upcoming = sorted([e for e in _dd_events if not e["past"]], key=lambda e: e["start"])
_dd_late = _dd_now - datetime.timedelta(days=DECKDUMP_LATE_DAYS)
_dd_events = _dd_upcoming + sorted([e for e in _dd_events if e["past"] and e["folder"][:4] >= DECKDUMP_FIRST_YEAR
                                    and datetime.datetime.fromisoformat(e["ends"]) > _dd_late], key=lambda e: e["ends"], reverse=True)
os.makedirs(BASE_FOLDER + "/deckdump", exist_ok=True)
with open(BASE_FOLDER + "/deckdump/index.html", "w", encoding="utf-8") as f:
    f.write(env.get_template("deckdump.html").render(
        deckdump_events=_dd_events, deckdump_brand=_DD_BRAND_KEYS.get(str(context.get("brand_name") or ""), ""),
        deckdump_color=next((c for b, u, c in _STATUS_BRANDS if b.lower() == str(context.get("brand_name") or "").lower()), "#333"),
        deckdump_contact=str(context.get("mailto") or "").replace("mailto:", ""),
        **context))
print("Writing out deckdump/index.html (hidden, not in sitemap): %s" % (", ".join("%s (%d talks)" % (e["folder"], len(e["talks"])) for e in _dd_events) or "no events in the window"))
# ── END DECK DUMP ────────────────────────────────────────────────────────────


# FACTORY (hidden, /factory/ - Marek 2026-10-16): the LIVE talk factory's page, identical on sreday, llmday and
# platformday. Manual tab (default): live-factory/MANUAL.md - in the sreday repo; the other brands fetch it from GitHub
# at build time. Factory tab: filled live in the browser from the factory's status.json on GitHub (pushed by the
# computer that runs the factory), this brand's events first. noindex, never in the sitemap.
# The team password's SHA-256 (the same on sreday, llmday, platformday and conf42.com/factory); "" = no gate.
_FACTORY_GATE_SHA256 = "54b6ca6e5c7e0eb7e2e0cfdda988cb822dcbb539661d3359c1ac12398061d267"
_fm_text = None
_fm_local = os.path.join("..", "live-factory", "MANUAL.md")
if os.path.exists(_fm_local):
    with open(_fm_local, encoding="utf-8") as _fm_f:
        _fm_text = _fm_f.read()
else:
    try:
        import urllib.request as _fm_req
        with _fm_req.urlopen("https://raw.githubusercontent.com/sreday/sreday/main/live-factory/MANUAL.md", timeout=20) as _fm_r:
            _fm_text = _fm_r.read().decode("utf-8")
    except Exception as _fm_e:                                    # noqa: BLE001 - the page still builds, pointing at sreday
        print("WARN factory: the manual was not fetched (%s)" % _fm_e)
        _fm_text = "# LIVE talk factory\n\nThe manual is at [sreday.com/factory](https://sreday.com/factory/)."
_fm_html = markdown.markdown(_fm_text, extensions=["tables", "pymdownx.superfences", "toc", "sane_lists"])
# the "With Claude" tab: live-factory/MANUAL-CLAUDE.md, the same way (local, else from GitHub)
_fmc_text = ""
_fmc_local = os.path.join("..", "live-factory", "MANUAL-CLAUDE.md")
if os.path.exists(_fmc_local):
    with open(_fmc_local, encoding="utf-8") as _fm_f:
        _fmc_text = _fm_f.read()
else:
    try:
        import urllib.request as _fm_req
        with _fm_req.urlopen("https://raw.githubusercontent.com/sreday/sreday/main/live-factory/MANUAL-CLAUDE.md", timeout=20) as _fm_r:
            _fmc_text = _fm_r.read().decode("utf-8")
    except Exception as _fm_e:                                    # noqa: BLE001 - the tab is left out
        print("WARN factory: the with-Claude manual was not fetched (%s)" % _fm_e)
_fmc_html = markdown.markdown(_fmc_text, extensions=["tables", "pymdownx.superfences", "toc", "sane_lists"]) if _fmc_text else ""
os.makedirs(BASE_FOLDER + "/factory", exist_ok=True)
with open(BASE_FOLDER + "/factory/index.html", "w", encoding="utf-8") as f:
    f.write(env.get_template("factory.html").render(factory_manual=_fm_html, factory_manual_claude=_fmc_html, factory_brand=_me or "SREday",
                                                    factory_gate=_FACTORY_GATE_SHA256, **context))
print("Writing out factory/index.html (hidden, not in sitemap)")

# MEETUPS
print(DIVIDER)
meetups = (context.get("meetups") or []) + (context.get("meetups_past") or [])
print(f"Generating {len(meetups)} meetup pages")
for meetup in meetups:
    print(f"Generating {meetup.get('name')} meetup subpage")
    try:
        # read the csv
        talks_raw = read_csv("./_db/" + meetup.get("talks"))
    except Exception as e:
        print("Couldn't read talks", e)
        continue

    # pick up the ids & photos
    for i, talk in enumerate(talks_raw):
        talk["id"] = str(i)
        photo = talk.get("photo")
        if photo:
            talk["photo_url"] = "../speakers/" + photo

    with open(BASE_FOLDER + "/" + meetup.get("url") + ".html", "w", encoding="utf-8") as f:
        print("Writing out", f.name)
        template = env.get_template("meetup.html")
        f.write(template.render(talks=talks_raw, meetup=meetup, **context))

# MEDIA KIT (Marek 2026-11-09): /mediakit/ - the whole family's media kit (logos, colours, banners, profile pictures, mascots,
# animations, event splashes), the same page on every site with this brand first. Files + index live on
# conf42.com/assets/brandkit/ (built once with conf42/brandkit/, never in CI).
os.makedirs(BASE_FOLDER + "/mediakit", exist_ok=True)   # rendered like the clean-url pages: _base.html, root-absolute assets
_html = env.get_template("mediakit.html").render(page="mediakit.html", mk_home="llmday", **context)
for _rel, _abs in (('href="assets/', 'href="/assets/'), ('src="assets/', 'src="/assets/'),
                   ('href="./assets/', 'href="/assets/'), ('src="./assets/', 'src="/assets/')):
    _html = _html.replace(_rel, _abs)
_html = _aeo.mediakit_inject(_html)   # the brand list as text, for readers that run no JavaScript (AEO)
with open(BASE_FOLDER + "/mediakit/index.html", "w", encoding="utf-8") as f:
    print("Writing out", f.name)
    f.write(_html)

# PUBLIC SPONSOR PAGE (AEO, Marek 2026-12-12): /sponsor/ - who attends (sourced figures only), the forms sponsoring takes,
# the floor price, and an enquiry form an AI assistant can fill in or pre-fill from the address; it posts to the same
# lead form backend as the home page (lead_form_url). No prices table: the per-event prospectuses stay noindex.
_aeo_home_pages = ["", "mediakit/"] + [str(m.get("url")) for m in meetups if m.get("url")]
if os.path.exists("_templates/sponsor.html"):
    os.makedirs(BASE_FOLDER + "/sponsor", exist_ok=True)
    _html = env.get_template("sponsor.html").render(page="sponsor.html", sponsor_facts=_aeo.sponsor_facts(context), **context)
    for _rel, _abs in (('href="assets/', 'href="/assets/'), ('src="assets/', 'src="/assets/'),
                       ('href="./assets/', 'href="/assets/'), ('src="./assets/', 'src="/assets/')):
        _html = _html.replace(_rel, _abs)
    with open(BASE_FOLDER + "/sponsor/index.html", "w", encoding="utf-8") as f:
        print("Writing out", f.name)
        f.write(_html)
    _aeo_home_pages.insert(1, "sponsor/")

# /sitemap.xml (every event's sitemap + the home pages) and /robots.txt naming it (AEO)
_aeo.write_root_files(BASE_FOLDER, context, _aeo_home_pages)
