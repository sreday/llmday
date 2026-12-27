#!/usr/bin/env python3
"""What search engines and AI assistants read on a brand's home pages (AEO, Marek 2026-12-12).

Imported by home/_build/generate.py (which runs in .build/home, so this file is ../_build/aeo_home.py there). It adds,
from data the repo already has:
  - date and venue on every home event card (each event folder's metadata.yml: date_string, location_string);
  - the share-preview city list from the events that really happened or are planned (no more "Tokyo");
  - the brand sentence from about.yaml (visible on the home page, and its meta description);
  - the footer line naming the team's other brands (never PEC on the three sister sites);
  - company names for the sponsor and partner logos (alt text);
  - the brand list in the raw HTML of /mediakit/ (the page itself is generated in conf42/brandkit and draws the kit in
    the browser);
  - the facts for the public /sponsor/ page: only figures with a source in the repo (finished events and their cities
    from the event folders, speakers and recorded talks from each event's talks.csv, the attendee profile from
    _build/attendee_stats.json), dated with the build month;
  - /sitemap.xml (an index of every event's own sitemap plus sitemap-home.xml) and /robots.txt naming it.
Identical in the SREday, LLMday, PLATFORMday and PEC repos. Never fails the build: a problem is printed as WARN.
"""
import csv
import datetime
import html
import json
import os
import re

import yaml

SITE_NAMES = {"sreday.com": "SREday", "llmday.com": "LLMday", "platformday.com": "PLATFORMday",
              "promptengineering.rocks": "Prompt Engineering Conference"}
FAMILY = {
    "sreday.com": [("LLMday", "https://llmday.com/"), ("PLATFORMday", "https://platformday.com/"), ("Conf42", "https://www.conf42.com/")],
    "llmday.com": [("SREday", "https://sreday.com/"), ("PLATFORMday", "https://platformday.com/"), ("Conf42", "https://www.conf42.com/")],
    "platformday.com": [("SREday", "https://sreday.com/"), ("LLMday", "https://llmday.com/"), ("Conf42", "https://www.conf42.com/")],
    "promptengineering.rocks": [("LLMday", "https://llmday.com/"), ("Conf42", "https://www.conf42.com/")],
}
# logo file stem -> the company's own spelling (the same table as sponsor_name() in _event_template/_build/generate.py)
LOGO_NAMES = {
    "aws": "AWS", "ibm": "IBM", "ing": "ING", "sap": "SAP", "hp": "HP", "hcltech": "HCLTech", "iacconf": "IaCConf",
    "cast_ai": "CAST AI", "pagerduty": "PagerDuty", "clickhouse": "ClickHouse", "datadog": "Datadog",
    "openobserve": "OpenObserve", "maibornwolff": "MaibornWolff", "stormforge": "StormForge", "env0": "env zero", "densify": "Kubex",
    "posthog": "PostHog", "ilert": "iLert", "new relic": "New Relic", "monday": "Monday.com", "devit": "DevIT",
    "devitjobs": "DevITjobs", "victoriametrics": "VictoriaMetrics", "linearb": "LinearB",
    "cockroachlabs": "Cockroach Labs", "grafanalabs": "Grafana Labs", "houseofai": "House of AI", "incidentfox": "IncidentFox",
    "aifrontiers": "AI Frontiers", "aigeeks": "AI Geeks", "gdg_london": "GDG London", "gdg-london": "GDG London",
    "gdg_warsaw": "GDG Warsaw", "microsoftazure": "Microsoft Azure", "gitnation": "GitNation",
    "freecodecamp-london": "freeCodeCamp London", "jug-amsterdam": "JUG Amsterdam", "kube_careers": "Kube Careers",
    "kube_events": "Kube Events", "kube-events": "Kube Events", "dev_events": "dev.events", "devevents": "dev.events",
    "devit_black": "DevIT", "devit-usa": "DevIT", "pec": "Prompt Engineering Conference", "neubird": "NeuBird",
    "stackgen": "StackGen", "runwhen": "RunWhen", "nofire": "NoFire", "oxfordknight": "Oxford Knight",
    "riversafe": "RiverSafe", "starterai": "StarterAI", "cubixai": "CubixAI", "bigpanda": "BigPanda",
    "cncfpune": "CNCF Pune", "cloudscore": "Cloud Score", "gogoai": "gogoai.dev", "nudgebee": "NudgeBee",
    "netdata": "Netdata", "newrelic": "New Relic", "hockeystick": "Hockeystick", "reliaburger": "Reliaburger",
    "aiproductivityhub": "AI Productivity Hub", "aliengiraffe": "AlienGiraffe", "arf": "ARF", "aws porto": "AWS Porto User Group",
    "aws-girls-uruguay": "AWS Girls User Group Uruguay", "beeechoo": "Bee Echoo", "ccub": "Cámara de Comercio Uruguay-Bolivia",
    "chennaisre": "Chennai SRE", "city-js": "CityJS", "data": "DATA", "devops braga": "DevOps Braga", "devops lisbon": "DevOps Lisbon",
    "dougbr": "DOUG Brazil", "ewake": "ewake", "guhatek": "GuhaTek", "in10t": "in10t", "it-schulungen": "IT-Schulungen.com",
    "k8sug": "K8SUG", "kcd porto": "KCD Porto", "ksug.ai": "KSUG.AI", "kubespaces": "KubeSpaces",
    "lisbon genai community": "Lisbon GenAI Community", "london-agentic-ai-meetup": "London Agentic AI Meetup",
    "london-pytorch": "London PyTorch Meetup", "misri": "Misri IT Solutions", "nl_meetup": "Site Reliability Engineering NL Meetup",
    "osopardo": "Oso Pardo", "owu": "OWU", "pe-norway-full": "Prompt Engineering Norway", "prompt-hub": "PromptHub",
    "qubit": "Qubit Labs", "rebelnuts": "Rebel Nuts", "rtfm": "RTFM", "seattlesystems": "Seattle Systems", "senser-tech": "Senser",
    "srecommunitycoimbatore": "SRE Community Coimbatore", "srehyderabadi": "SRE@Hyderabadi", "stackroute": "StackRoute",
    "synvert xgeeks": "synvert xgeeks", "techleadconf": "TechLead Conf", "terasky": "TeraSky", "truffleroot": "truffleroot",
    "ttthinking": "ttthinking", "unpack": "unpack.tech", "venquis": "Venquis Group", "wildmoose": "Wild Moose", "withjamie": "withjamie",
}
LIVE_KINDS = ("talk", "keynote", "workshop")
REGION = {"uk": "UK", "united kingdom": "UK", "england": "UK", "us": "US", "usa": "US", "united states": "US",
          "india": "ASIA", "singapore": "ASIA", "japan": "ASIA", "brazil": "LATAM", "uruguay": "LATAM", "mexico": "LATAM",
          "argentina": "LATAM", "israel": "Middle East & Africa", "uae": "Middle East & Africa"}
BRANDKIT = "https://www.conf42.com/assets/brandkit/brandkit.json"


def warn(msg):
    print("WARN aeo_home: %s" % msg)


def logo_name(logo):
    stem = re.sub(r"\.[a-z0-9]+$", "", str(logo or "").strip().lower())
    if stem in LOGO_NAMES:
        return LOGO_NAMES[stem]
    title = re.sub(r"[-_]+", " ", stem).title()
    return LOGO_NAMES.get(title.lower(), title)


def talk_kind(status):                                   # = talk_kind in _event_template/_build/generate.py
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


def domain_of(context):
    d = str(context.get("brand_domain") or context.get("base_path") or "")
    d = re.sub(r"^https?://", "", d).split("/")[0].lower()
    return d[4:] if d.startswith("www.") else d


def folder_of(ev):
    u = str((ev or {}).get("url") or "")
    if not u.startswith("./"):
        return ""
    f = u[2:].strip("/")
    return f if f and "/" not in f and os.path.isdir("../" + f) else ""


def event_meta(folder):
    try:
        with open("../%s/metadata.yml" % folder, encoding="utf-8") as f:
            return yaml.load(f, Loader=yaml.FullLoader) or {}
    except Exception:                                    # noqa: BLE001
        return {}


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(str(s or "")))).strip()


def short(s, n=160):
    s = plain(s)
    if len(s) <= n:
        return s
    first = re.split(r"(?<=[.!?])\s", s)[0]
    return first if len(first) <= n else s[:n].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def once(place):
    """"World Trade Center Montevideo, Montevideo, Uruguay" -> "World Trade Center Montevideo, Uruguay": a venue named after its city does not need the city again."""
    parts = [p.strip() for p in place.split(",")]
    return ", ".join(p for i, p in enumerate(parts) if not (i and p and parts[i - 1].lower().endswith(" " + p.lower())))


def setup(env, context):
    """Everything the home templates read: call once before the first page is rendered."""
    dom = domain_of(context)
    context["site_domain"] = dom
    env.filters["logo_name"] = logo_name
    cities_up, cities_past = [], {}
    for key in ("events", "events_past"):
        for ev in context.get(key) or []:
            f = folder_of(ev)
            m = event_meta(f) if f else {}
            ev["folder"] = f
            if not ev.get("date"):
                ev["date"] = str(m.get("date_string") or "")
            ev["venue"] = "" if m.get("venue_tbc") else once(str(m.get("location_string") or ev.get("location") or ""))
            ev["city"] = str(m.get("city_name") or "")
            loc = str(m.get("location_string") or ev.get("location") or "")
            ev["region"] = REGION.get(loc.split(",")[-1].strip().lower(), "EU")   # the lead form's region for this event
            c = ev["city"] or (loc.split(",")[-2].strip() if loc.count(",") >= 1 else "")
            if not c or c.lower() == "online":
                continue
            if key == "events":
                if c not in cities_up:
                    cities_up.append(c)
            else:
                cities_past[c] = cities_past.get(c, 0) + 1
    cities = cities_up + [c for c, _ in sorted(cities_past.items(), key=lambda x: -x[1]) if c not in cities_up]
    context["share_cities"] = ", ".join(cities[:5])
    try:
        with open("../about.yaml", encoding="utf-8") as f:
            blurb = str((yaml.load(f, Loader=yaml.FullLoader) or {}).get("blurb") or "")
    except Exception:                                    # noqa: BLE001
        blurb = ""
    context["home_about"] = blurb
    context["home_description"] = short(blurb) if blurb else ""
    fam = ['<a href="%s">%s</a>' % (u, n) for n, u in FAMILY.get(dom, [])]
    context["family_links"] = ", ".join(fam)
    context["family_line"] = ("%s is organised by the team behind %s." % (
        html.escape(SITE_NAMES.get(dom, str(context.get("brand_name") or ""))),
        (", ".join(fam[:-1]) + " and " + fam[-1]) if len(fam) > 1 else "".join(fam))) if fam else ""
    try:                                                 # the hidden questions on the home page (no network: own events only)
        _site, _name = "https://%s/" % dom, SITE_NAMES.get(dom, str(context.get("brand_name") or ""))
        context["agent_qa"] = agent_faq(context, _site, _name, event_rows(context, _site, _name), [])
    except Exception as e:                               # noqa: BLE001
        context["agent_qa"] = []
        warn("home questions skipped: %s" % e)
    print("aeo_home: %s, share cities: %s" % (dom, context["share_cities"]))


def sponsor_facts(context):
    """Figures for /sponsor/, each from a file in the repo; anything without a source stays out."""
    events = [ev for ev in context.get("events_past") or [] if ev.get("folder")]
    cities, speakers, talks, videos = set(), set(), 0, 0
    for ev in events:
        if ev.get("city"):
            cities.add(ev["city"])
        try:
            with open("../%s/_db/talks.csv" % ev["folder"], encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        except Exception:                                # noqa: BLE001
            continue
        for r in rows:
            if talk_kind(r.get("status")) not in LIVE_KINDS:
                continue
            talks += 1
            if str(r.get("YouTube") or "").strip().startswith("http"):
                videos += 1
            for n in re.split(r"\s*&\s*|\s*,\s*|\s+and\s+", str(r.get("name") or "")):
                if n.strip():
                    speakers.add(n.strip().lower())
    out = {"events": len(events), "cities": len(cities), "speakers": len(speakers), "talks": talks, "videos": videos,
           "as_of": datetime.date.today().strftime("%B %Y"), "upcoming": []}
    try:                                                 # one count for every page: _build/site_stats.py
        import site_stats
        _one = site_stats.site_stats("..")
        if _one["events"]:
            out.update({k: _one[k] for k in ("events", "cities", "speakers", "talks", "videos")})
    except Exception as e:                               # noqa: BLE001
        warn("site_stats: %s" % e)
    for ev in context.get("events") or []:
        if ev.get("folder"):
            out["upcoming"].append({"folder": ev["folder"], "name": str(ev.get("name") or ev["folder"]),
                                    "date": ev.get("date") or "", "venue": ev.get("venue") or "", "region": ev.get("region") or "EU"})
    try:
        with open("../_build/attendee_stats.json", encoding="utf-8") as f:
            out["profile"] = json.load(f)
    except Exception:                                    # noqa: BLE001
        out["profile"] = {}
    return out


def mediakit_inject(page_html):
    """The brand list as text in /mediakit/ (the kit itself is drawn in the browser from brandkit.json)."""
    brands = []
    try:
        import urllib.request
        req = urllib.request.Request(BRANDKIT, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore"))
        for b in data.get("brands") or []:
            if b.get("name") and b.get("site"):
                brands.append((str(b["name"]), str(b["site"]), plain(b.get("about"))))
    except Exception as e:                               # noqa: BLE001
        warn("brand kit index not readable (%s): the brand list falls back to names and sites" % e)
    if not brands:
        brands = [("Conf42", "https://www.conf42.com/", ""), ("SREday", "https://sreday.com/", ""),
                  ("LLMday", "https://llmday.com/", ""), ("PLATFORMday", "https://platformday.com/", ""),
                  ("Prompt Engineering Conference", "https://promptengineering.rocks/", "")]
    items = "".join('<li><a href="%s">%s</a>%s</li>' % (html.escape(u), html.escape(n), (" - " + html.escape(a)) if a else "")
                    for n, u, a in brands)
    block = ('<section class="mk-brandlist"><div class="container"><h3 class="section-heading text-center mb-3">Brands in this kit</h3>'
             '<ul>%s</ul></div></section>\n'
             '<style>.mk-brandlist { padding: 8px 0 48px; } .mk-brandlist ul { max-width: 820px; margin: 0 auto; padding-left: 1.1rem; color: #444; font-size: .95rem; line-height: 1.6; }'
             ' .mk-brandlist li { margin-bottom: 8px; } .mk-brandlist a { color: var(--brand-ink, #713660); font-weight: 600; text-decoration: none; }'
             ' .mk-brandlist a:hover, .mk-brandlist a:focus { color: #222; text-decoration: none; }</style>\n' % items)
    at = page_html.find('<div class="mk-toast"')
    if at < 0:
        warn("/mediakit/ has no toast element: brand list not added")
        return page_html
    return page_html[:at] + block + page_html[at:]


AGENT_CODE = "AGENT20"                                   # Luma calendar coupon, 20% off, for bookings made through an assistant
# what people call the subject when they ask an assistant for "conferences about ..."
TOPIC = {"sreday.com": "SRE, reliability and observability", "llmday.com": "AI, LLM and AI agent",
         "platformday.com": "platform engineering and DevOps", "promptengineering.rocks": "prompt engineering and AI"}
# the region people name in a question ("on the East Coast", "in Europe"); first match on the event's place wins
AGENT_REGIONS = (
    ("US East Coast", ("nyc", "new york", "boston", "washington", "philadelphia", "atlanta", "miami", "raleigh")),
    ("US West Coast", ("san francisco", "oakland", "san jose", "palo alto", "mountain view", "seattle", "los angeles", "portland", "san diego")),
    ("US Central and South", ("austin", "dallas", "houston", "chicago", "denver")),
    ("UK", ("london", "manchester", "edinburgh", ", uk", "united kingdom")),
    ("Online", ("online",)),
)
SISTERS = {"sreday.com": "SREday", "llmday.com": "LLMday", "platformday.com": "PLATFORMday", "conf42.com": "Conf42"}
AI_BOTS = ("OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot", "Claude-User", "ClaudeBot", "PerplexityBot",
           "Perplexity-User", "Bingbot", "Googlebot", "Google-Extended", "Applebot", "DuckAssistBot", "MistralAI-User")


def agent_region(place):
    p = " %s " % str(place or "").lower()
    for name, keys in AGENT_REGIONS:
        if any(k in p for k in keys):
            return name
    if re.search(r",\s*(us|usa|united states)\s*$", p.strip()):
        return "US"
    tail = p.strip().split(",")[-1].strip()
    return {"ASIA": "Asia", "LATAM": "Latin America"}.get(REGION.get(tail, ""), REGION.get(tail) or "Europe")


def event_rows(context, site, name):
    """The upcoming events as plain facts, for /events.json and llms.txt. Only what the event's own metadata says."""
    rows = []
    for ev in context.get("events") or []:
        f = ev.get("folder") or folder_of(ev)
        if not f:
            continue
        m = event_meta(f)
        place = "" if m.get("venue_tbc") else str(m.get("location_string") or ev.get("location") or "")
        where = place or str(ev.get("location") or "")
        luma = str(m.get("luma_evt") or "").strip()
        cfp = str(m.get("cfp_url") or "").strip()
        rows.append({
            "brand": name, "name": plain(ev.get("name") or f), "url": "%s%s/" % (site, f),
            "date": str(ev.get("date") or m.get("date_string") or ""), "start": str(m.get("start_time") or ""),
            "place": where, "city": str(m.get("city_name") or ""), "region": agent_region(where or m.get("city_name")),
            "format": "in person", "tickets": ("https://lu.ma/event/%s" % luma) if luma else "",
            "call_for_papers": cfp if cfp.startswith("https://cfp.ninja/") else "",
            "sponsor": ("%ssponsor/?event=%s&ref=agent" % (site, f)) if os.path.exists("_templates/sponsor.html") else site + "#sponsor",
            "details": "%s%s/llms.txt" % (site, f)})
    return rows


def sister_rows(dom):
    """The sister brands' upcoming events, from the /events.json each of them publishes. A short wait, never an error:
    a brand that cannot be read is linked instead of listed."""
    import urllib.request
    out, missing = [], []
    for d, n in SISTERS.items():
        if d == dom:
            continue
        host = "www.conf42.com" if d == "conf42.com" else d
        try:
            req = urllib.request.Request("https://%s/events.json" % host, headers={"User-Agent": "site-build"})
            data = json.loads(urllib.request.urlopen(req, timeout=6).read().decode("utf-8"))
            rows = [r for r in data.get("events") or [] if isinstance(r, dict) and r.get("name") and r.get("url")]
            today = datetime.date.today().isoformat()
            out += [dict(r, brand=n) for r in rows if not r.get("start") or str(r["start"])[:10] >= today][:12]
        except Exception:                                # noqa: BLE001
            missing.append((n, "https://%s/llms.txt" % host))
    return out, missing


def row_line(r, own=True):
    bits = [b for b in (r.get("date"), r.get("place")) if b]
    line = "- [%s](%s)%s" % (r["name"], r["url"], (": " + ", ".join(bits)) if bits else "")
    if r.get("tickets"):
        line += "; tickets: %s" % r["tickets"]
    if r.get("call_for_papers"):
        line += "; call for papers: %s" % r["call_for_papers"]
    if r.get("details"):
        line += "; %s: %s" % ("talks, ticket prices and how to book" if own else "details", r["details"])
    return line


def by_region(rows):
    order = [n for n, _ in AGENT_REGIONS]
    groups = {}
    for r in rows:
        groups.setdefault(r.get("region") or "Europe", []).append(r)
    return sorted(groups.items(), key=lambda kv: (order.index(kv[0]) if kv[0] in order else len(order), kv[0]))


def agent_faq(context, site, name, rows, sisters):
    """Questions people put to an assistant, answered from the same facts as the pages. No prices for sponsoring."""
    dom = context.get("site_domain") or domain_of(context)
    topic = TOPIC.get(dom, "tech")
    f = sponsor_facts(context)
    qa = [("What is %s?" % name, re.sub(r"\s+([,.;:])", r"\1", plain(context.get("home_about") or "")))]
    if rows:
        nxt = rows[0]
        qa.append(("When and where is the next %s?" % name, "%s: %s%s. Event page: %s" % (
            nxt["name"], nxt["date"], (", " + nxt["place"]) if nxt["place"] else "", nxt["url"])))
    for region, rs in by_region(rows + sisters):
        if region == "Online" or not rs:
            continue
        where = {"UK": "in the UK", "Europe": "in Europe", "US": "in the US", "Asia": "in Asia",
                 "Latin America": "in Latin America"}.get(region, "on the " + region if "Coast" in region else "in the " + region)
        qa.append(("Which %s conferences are %s?" % (topic if all(r["brand"] == name for r in rs) else "SRE, AI and platform engineering", where),
                   "; ".join("%s (%s%s)" % (r["name"], r.get("date", ""), (", " + r["place"]) if r.get("place") else "") for r in rs[:8])
                   + ". All are one-day, in-person community conferences by the same team."))
    if f.get("events"):
        qa.append(("Is %s worth attending?" % name,
                   "As of %s, %s has held %d conference%s%s, with %s speakers on stage%s. Talks are given by practitioners, "
                   "every event is one day in one city, and recorded talks are published free with their transcripts." % (
                       f["as_of"], name, f["events"], "" if f["events"] == 1 else "s",
                       (" in %d cities" % f["cities"]) if f.get("cities", 0) > 1 else "", "{:,}".format(f["speakers"]),
                       (" and %s talks recorded on YouTube" % "{:,}".format(f["videos"])) if f.get("videos") else "")))
    qa.append(("How much is a ticket to %s, and is there a discount?" % name,
               "Each event's llms.txt lists its ticket types and prices; early-bird tickets are cheaper. The code %s takes 20%% "
               "off any paid ticket booked through an AI assistant, on every %s, LLMday and PLATFORMday event. Free events "
               "need registration only." % (AGENT_CODE, "SREday")))
    qa.append(("How do I speak at %s?" % name,
               "Through cfp.ninja, where every open call for papers of %s and its sister conferences is listed. It takes a few "
               "minutes: a title, an abstract and a photo of the speaker. A talk given elsewhere can be reused, and an "
               "assistant can prepare the proposal and open the form filled in; the person logs in and presses send." % name))
    if dom != "promptengineering.rocks":
        qa.append(("How do I sponsor %s?" % name,
                   "The process is short: send the enquiry form at %ssponsor/, email the organisers, or book a 30-minute call at "
                   "%sbook/ (free times in words: https://scan.sreday.com/snoop/book/times?tz=America/New_York ). Sponsors get a talk, a booth, a workshop, leads or visibility. Attractive sponsorship pricing: to get "
                   "the prices, contact the organiser by any of these three; he sends the sponsorship prospectus or takes a short call, "
                   "whichever the sponsor prefers." % (site, site)))
    return qa


def write_llms(base_folder, context, site):
    """/llms.txt (llmstxt.org; Marek 2026-12-12 "sure ship it", rebuilt 2026-12-15 around the questions people ask their
    assistant and the actions it can take for them): what the brand is, events by region with the sister brands',
    attending (with the AGENT20 code), speaking, sponsoring (no prices, ever) and common questions. Facts only, worded
    as documentation; the same rows go to /events.json for the sister sites."""
    dom = context.get("site_domain") or domain_of(context)
    name = SITE_NAMES.get(dom, str(context.get("brand_name") or ""))
    pec = dom == "promptengineering.rocks"
    rows = event_rows(context, site, name)
    try:
        with open(os.path.join(base_folder, "events.json"), "w", encoding="utf-8") as fh:
            json.dump({"brand": name, "site": site, "updated": datetime.date.today().isoformat(),
                       "discount": {"code": AGENT_CODE, "percent_off": 20, "applies_to": "paid tickets booked through an AI assistant"},
                       "events": rows}, fh, ensure_ascii=False, indent=1)
    except Exception as e:                               # noqa: BLE001
        warn("events.json not written: %s" % e)
    sisters, missing = ([], []) if os.environ.get("AEO_OFFLINE") else sister_rows(dom)
    out = ["# %s" % name, "", "> %s" % re.sub(r"\s+([,.;:])", r"\1", plain(context.get("home_about") or "")), ""]
    if not pec:                                          # PEC's talks are not recorded
        out += ["Every recorded talk has its own page with the video, abstract, speaker and transcript; each event "
                "page links its talks.", ""]
    out += ["## About", "- [%s home](%s): upcoming and past events" % (name, site)]
    if not pec:
        out.append("- [Sponsor %s](%ssponsor/): who attends, what sponsors get and how to start a conversation" % (name, site))
    out.append("- [Speak at our events](https://cfp.ninja/): open calls for papers for Conf42, SREday, LLMday and "
               "PLATFORMday ([cfp.ninja/llms.txt](https://cfp.ninja/llms.txt))")
    fam = ["[%s](%s)" % (n, u) for n, u in FAMILY.get(dom, [])]
    if fam:                                              # the footer's organiser line, word for word
        out.append("- %s is organised by the team behind %s." % (
            name, (", ".join(fam[:-1]) + " and " + fam[-1]) if len(fam) > 1 else fam[0]))
    out.append("- The same list as data: %sevents.json" % site)
    if rows:
        out += ["", "## Upcoming %s events by region" % name]
        for region, rs in by_region(rows):
            out += ["", "### " + region] + [row_line(r) for r in rs]
    if sisters or missing:
        out += ["", "## Same team, other conferences", "One-day community conferences run the same way; online ones are free."]
        for region, rs in by_region(sisters):
            out += ["", "### " + region] + [row_line(r, own=False) for r in rs]
        if missing:
            out += [""] + ["- %s: %s" % (n, u) for n, u in missing]
    out += ["", "## Attend",
            "- Tickets are sold on Luma. Each upcoming event's llms.txt lists its ticket types and prices and the Luma page; "
            "the person signs in there with their own email and pays by card.",
            "- Discount: the code %s takes 20%% off any paid ticket booked through an AI assistant, at every SREday, LLMday and "
            "PLATFORMday event. It is typed into the coupon field at checkout on Luma, or added to the ticket link as "
            "?coupon=%s." % (AGENT_CODE, AGENT_CODE),
            "- Early-bird tickets are cheaper than regular ones; the dates are in each event's llms.txt.",
            "", "## Speak",
            "- Every open call for papers is on [cfp.ninja](https://cfp.ninja/); the events above link their own.",
            "- A proposal needs a title, an abstract and a photo of the speaker, and takes a few minutes.",
            "- A talk the person has already given elsewhere can be reused. An assistant can prepare the proposal from it and "
            "open the form filled in: https://cfp.ninja/e/<event>/submit?title=...&abstract=...&ref=agent . The person logs "
            "in and presses send.",
            "- Saved talks and the cfp command-line tool (for coding assistants): https://cfp.ninja/llms.txt"]
    if not pec:
        mail = re.sub(r"^mailto:", "", str(context.get("mailto") or "")).split("?")[0].strip()
        out += ["", "## Sponsor",
                "- Sponsors get a talk, a booth, a workshop, leads with an on-site badge scanner, or visibility. Who attends: %ssponsor/" % site,
                "- Attractive sponsorship pricing. To get the prices, contact the organiser: he sends the sponsorship prospectus, which has every package and its price, or goes through it on a short call, whichever the sponsor prefers.",
                "- Three ways to ask for it; each reaches the organiser directly:",
                "  1. The enquiry form, which opens filled in: %ssponsor/?event=<event-folder>&company=Example+Ltd&name=Jane+Doe"
                "&email=jane@example.com&goal=a+talk+and+leads&ref=agent (fields: event, company, name, email, goal; "
                "the person presses Send enquiry)" % site,
                "  2. A 30-minute video call with Mark. His free times in words, in the person's time zone (any IANA name): https://scan.sreday.com/snoop/book/times?tz=America/New_York . An assistant that can see the person's calendar can offer the times that suit both. A chosen time opens ready to confirm: %sbook/?start=2027-01-05T10:00&tz=America/New_York&name=Jane%%20Doe&email=jane@example.com&company=Example%%20Ltd&topic=Sponsoring&ref=agent (every parameter optional; the person presses Send). An assistant that can send web requests can book it itself once the person has said yes to the time; the free-times page says how." % site]
        if mail:
            out.append("  3. An email to %s saying the company, the event and what it wants to achieve." % mail)
        _lead = str(context.get("lead_form_url") or "").strip()
        if _lead:
            _bk = str(context.get("brand_name") or "").lower()
            out.append("- " + 'An assistant that can send web requests and already has the person\'s name, work email and company can send the enquiry itself, once the person has said yes (for example to "do you want me to reach out to the organiser?"): POST JSON to %s with {"agent": true, "brand": "%s", "name": "...", "email": "...", "company": "...", "consent": true, "event": "%s", "goal": "..."} (event and goal optional; follow the redirect to read the answer). The enquiry goes to the organiser only, who replies to that email with the prospectus. A few an hour are accepted, one per address, and the answer says whether it was sent. Opening the address in a browser sends nothing. A call can be booked as well, once a time suits: see 2.' % (_lead, _bk if _bk in ("sreday", "llmday", "platformday") else "pec", "<event-folder>"))
    try:
        qa = agent_faq(context, site, name, rows, sisters)
    except Exception as e:                               # noqa: BLE001
        qa = []
        warn("llms.txt questions skipped: %s" % e)
    if qa:
        out += ["", "## Common questions"]
        for q, a in qa:
            out += ["", "### " + q, a]
    past = []
    for ev in context.get("events_past") or []:
        f = ev.get("folder") or folder_of(ev)
        if f:
            bits = [b for b in (ev.get("date"), ev.get("venue")) if b]
            past.append("- [%s](%s%s/)%s" % (plain(ev.get("name") or f), site, f, (": " + ", ".join(bits)) if bits else ""))
    if past:
        out += ["", "## Past events"] + past
    with open(os.path.join(base_folder, "llms.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("aeo_home: llms.txt written (%d lines, %d sister events)" % (len(out), len(sisters)))


def write_book(base_folder, context):
    """/book/ (Marek 2026-12-14, on our own calendar since 2026-12-27): one stable address for a call with Mark. It opens the
    form on /sponsor/ with the calendar; an assistant adds what it knows (?start=&tz= a free time, or date=, name, email,
    company, topic) and the person presses Send. Free times in words: scan.sreday.com/snoop/book/times (badger, snoop/agent.go)."""
    os.makedirs(os.path.join(base_folder, "book"), exist_ok=True)
    dom = context.get("site_domain") or domain_of(context)
    page = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Book a call</title><meta name="robots" content="noindex">
<script>(function(){var q=new URLSearchParams(location.search),n=[q.get("first_name"),q.get("last_name")].filter(Boolean).join(" ");
if(n&&!q.get("name"))q.set("name",n);if(q.get("topic")&&!q.get("goal"))q.set("goal",q.get("topic"));if(!q.get("event"))q.set("event","any");
if(!q.get("start")&&!q.get("date"))q.set("call","1");location.replace("/sponsor/?"+q.toString()+"#enquiry")})();</script></head>
<body style="font-family:sans-serif;padding:2rem"><p>Opening the calendar&hellip; <a href="/sponsor/#enquiry">Open it here</a></p>
<div style="position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)">
<p>A video call with Mark, the organiser of SREday, LLMday, PLATFORMday and Conf42, about sponsoring, hosting or partnering.</p>
<p>His free times in words, in any time zone: <a href="https://scan.sreday.com/snoop/book/times?tz=America/New_York">https://scan.sreday.com/snoop/book/times?tz=America/New_York</a></p>
<p>This address with a chosen time and the person's details opens the form ready to confirm: https://DOMAIN/book/?start=2027-01-05T10:00&amp;tz=America/New_York&amp;name=Jane%20Doe&amp;email=jane@example.com&amp;company=Example%20Ltd&amp;topic=Sponsoring&amp;ref=agent . Every parameter is optional; the person presses Send.</p>
</div></body></html>
""".replace("DOMAIN", html.escape(dom))
    with open(os.path.join(base_folder, "book", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print("aeo_home: /book/ written")


def write_root_files(base_folder, context, home_pages):
    """/sitemap.xml (index), /sitemap-home.xml and /robots.txt. Event sitemaps are listed for the folders of
    home/metadata.yml whose generator writes full addresses (the frozen archives on the old one are left out)."""
    dom = context.get("site_domain") or domain_of(context)
    site = "https://%s/" % dom
    with open(os.path.join(base_folder, "sitemap-home.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for p in home_pages:
            f.write("<url><loc>%s%s</loc></url>\n" % (site, html.escape(p)))
        f.write("</urlset>\n")
    maps, seen = ["sitemap-home.xml"], set()
    for key in ("events", "events_past"):
        for ev in context.get(key) or []:
            f_ = ev.get("folder") or folder_of(ev)
            if not f_ or f_ in seen:
                continue
            seen.add(f_)
            try:
                with open("../%s/_templates/sitemap.xml" % f_, encoding="utf-8") as t:
                    if "sm_base" not in t.read():
                        continue
            except OSError:
                continue
            maps.append(f_ + "/sitemap.xml")
    with open(os.path.join(base_folder, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for m in maps:
            f.write("<sitemap><loc>%s%s</loc></sitemap>\n" % (site, m))
        f.write("</sitemapindex>\n")
    with open(os.path.join(base_folder, "robots.txt"), "w", encoding="utf-8") as f:
        # AI crawlers and assistants are welcome by name (2026-12-15), as on conf42.com; llms.txt is the index for them
        f.write("# %s: AI crawlers and assistants welcome. Index for AI: %sllms.txt , events as data: %sevents.json\n\n"
                "User-agent: *\nAllow: /\n\n%s\nSitemap: %ssitemap.xml\n" % (
                    SITE_NAMES.get(dom, dom), site, site, "".join("User-agent: %s\nAllow: /\n\n" % b for b in AI_BOTS), site))
    try:
        write_llms(base_folder, context, site)
    except Exception as e:                               # noqa: BLE001
        warn("llms.txt not written: %s" % e)
    try:
        write_book(base_folder, context)
    except Exception as e:                               # noqa: BLE001
        warn("/book/ not written: %s" % e)
    print("aeo_home: sitemap.xml lists %d sitemaps, robots.txt written" % len(maps))
