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
    "openobserve": "OpenObserve", "maibornwolff": "MaibornWolff", "stormforge": "StormForge", "env0": "env0",
    "posthog": "PostHog", "ilert": "iLert", "new relic": "New Relic", "monday": "Monday.com", "devit": "DevIT",
    "devitjobs": "DevITjobs", "victoriametrics": "VictoriaMetrics", "linearb": "LinearB",
    "cockroachlabs": "Cockroach Labs", "grafanalabs": "Grafana Labs", "houseofai": "House of AI", "incidentfox": "IncidentFox",
    "aifrontiers": "AI Frontiers", "aigeeks": "AI Geeks", "gdg_london": "GDG London", "gdg-london": "GDG London",
    "gdg_warsaw": "GDG Warsaw", "microsoftazure": "Microsoft Azure", "gitnation": "GitNation",
    "freecodecamp-london": "freeCodeCamp London", "jug-amsterdam": "JUG Amsterdam", "kube_careers": "Kube Careers",
    "kube_events": "Kube Events", "kube-events": "Kube Events", "dev_events": "dev.events", "devevents": "dev.events",
    "devit_black": "DevIT", "devit-usa": "DevIT", "pec": "Prompt Engineering Conference", "neubird": "NeuBird",
    "stackgen": "StackGen", "runwhen": "RunWhen", "nofire": "NoFire", "oxfordknight": "Oxford Knight",
    "riversafe": "RiverSafe", "starterai": "StarterAI", "cubixai": "CubixAI",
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
            ev["venue"] = "" if m.get("venue_tbc") else str(m.get("location_string") or ev.get("location") or "")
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
             ' .mk-brandlist li { margin-bottom: 8px; } .mk-brandlist a { color: var(--mk-accent, #713660); font-weight: 600; text-decoration: none; }'
             ' .mk-brandlist a:hover, .mk-brandlist a:focus { color: #222; text-decoration: none; }</style>\n' % items)
    at = page_html.find('<div class="mk-toast"')
    if at < 0:
        warn("/mediakit/ has no toast element: brand list not added")
        return page_html
    return page_html[:at] + block + page_html[at:]


def write_llms(base_folder, context, site):
    """/llms.txt (llmstxt.org; Marek 2026-12-12 "sure ship it"): what the brand is (about.yaml's two sentences), its
    events with dates and places, the public sponsor page and cfp.ninja. Facts only; read mostly by coding assistants."""
    dom = context.get("site_domain") or domain_of(context)
    name = SITE_NAMES.get(dom, str(context.get("brand_name") or ""))
    out = ["# %s" % name, "", "> %s" % re.sub(r"\s+([,.;:])", r"\1", plain(context.get("home_about") or "")), ""]
    if dom != "promptengineering.rocks":                 # PEC's talks are not recorded
        out += ["Every recorded talk has its own page with the video, abstract, speaker and transcript; each event "
                "page links its talks.", ""]
    out += ["## About", "- [%s home](%s): upcoming and past events" % (name, site)]
    if os.path.exists(os.path.join(base_folder, "sponsor", "index.html")) or dom != "promptengineering.rocks":
        out.append("- [Sponsor %s](%ssponsor/): who attends and how to start a conversation; sponsorships start from "
                   "\u00a31,000" % (name, site))
    out.append("- [Speak at our events](https://cfp.ninja/): open calls for papers for Conf42, SREday, LLMday and "
               "PLATFORMday ([cfp.ninja/llms.txt](https://cfp.ninja/llms.txt))")
    fam = ["[%s](%s)" % (n, u) for n, u in FAMILY.get(dom, [])]
    if fam:                                              # the footer's organiser line, word for word
        out.append("- %s is organised by the team behind %s." % (
            name, (", ".join(fam[:-1]) + " and " + fam[-1]) if len(fam) > 1 else fam[0]))
    # how a person's assistant acts for them (Marek 2026-12-14, "Good for people, operable by AI assistants")
    out += ["", "## Tickets, speaking, a call with the organisers",
            "- Tickets: each upcoming event below links its own llms.txt with the ticket types, prices and the Luma page "
            "where the person registers and pays.",
            "- Speaking: open calls for papers are on [cfp.ninja](https://cfp.ninja/); a proposal needs a title, an abstract "
            "and a photo of the speaker.",
            "- A 30-minute call about sponsoring or partnering: %sbook/?name=Jane%%20Doe&email=jane@example.com&company="
            "Example%%20Ltd&topic=Sponsoring&date=YYYY-MM-DD opens the calendar with the details filled in; every parameter "
            "is optional and the person picks the time." % site]
    for key, title in (("events", "Upcoming events"), ("events_past", "Past events")):
        rows = []
        for ev in context.get(key) or []:
            f = ev.get("folder") or folder_of(ev)
            if not f:
                continue
            bits = [b for b in (ev.get("date"), ev.get("venue")) if b]
            row = "- [%s](%s%s/)%s" % (plain(ev.get("name") or f), site, f, (": " + ", ".join(bits)) if bits else "")
            if key == "events":
                try:
                    with open("../%s/metadata.yml" % f, encoding="utf-8") as fh:
                        md = yaml.safe_load(fh) or {}
                except (OSError, yaml.YAMLError):
                    md = {}
                if md.get("luma_evt"):
                    row += "; tickets: https://lu.ma/event/%s" % md["luma_evt"]
                row += "; details, prices and how to book: %s%s/llms.txt" % (site, f)
            rows.append(row)
        if rows:
            out += ["", "## " + title] + rows
    with open(os.path.join(base_folder, "llms.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("aeo_home: llms.txt written (%d lines)" % len(out))


BOOKING_URL = "https://calendly.com/sreday/30min"     # the sponsor call on every brand (event metadata calendly_sponsor_url)


def write_book(base_folder, context):
    """/book/ (Marek 2026-12-14): one stable address for a call with the organisers. A person lands on the calendar; an
    assistant booking for its user adds ?name=&email=&company=&topic=&date=YYYY-MM-DD and Calendly opens filled in
    (company and topic go to the first question, a1). Explained in llms.txt."""
    cal = str(context.get("calendly_sponsor_url") or BOOKING_URL)
    os.makedirs(os.path.join(base_folder, "book"), exist_ok=True)
    page = ("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>Book a call</title><meta name=\"robots\" content=\"noindex\">"
            "<script>(function(){var q=new URLSearchParams(location.search),o=new URLSearchParams(),g=function(k){return (q.get(k)||\"\").trim()};"
            "var n=g(\"name\")||[g(\"first_name\"),g(\"last_name\")].filter(Boolean).join(\" \");if(n)o.set(\"name\",n);if(g(\"email\"))o.set(\"email\",g(\"email\"));"
            "var a=[g(\"company\")&&\"Company: \"+g(\"company\"),g(\"topic\")&&\"Topic: \"+g(\"topic\")].filter(Boolean).join(\". \");if(a)o.set(\"a1\",a);"
            "if(/^\\d{4}-\\d{2}-\\d{2}$/.test(g(\"date\"))){o.set(\"date\",g(\"date\"));o.set(\"month\",g(\"date\").slice(0,7))}"
            "else if(/^\\d{4}-\\d{2}$/.test(g(\"month\")))o.set(\"month\",g(\"month\"));"
            "var s=o.toString();location.replace(%(cal)s+(s?\"?\"+s:\"\"))})();</script>"
            "<noscript><meta http-equiv=\"refresh\" content=\"0; url=%(raw)s\"></noscript>"
            "<p style=\"font-family:sans-serif;padding:2rem\">Opening the calendar&hellip; <a href=\"%(raw)s\">Open it here</a></p></html>\n"
            % {"cal": json.dumps(cal), "raw": html.escape(cal)})
    with open(os.path.join(base_folder, "book", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print("aeo_home: /book/ written (%s)" % cal)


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
        f.write("User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % site)
    try:
        write_llms(base_folder, context, site)
    except Exception as e:                               # noqa: BLE001
        warn("llms.txt not written: %s" % e)
    try:
        write_book(base_folder, context)
    except Exception as e:                               # noqa: BLE001
        warn("/book/ not written: %s" % e)
    print("aeo_home: sitemap.xml lists %d sitemaps, robots.txt written" % len(maps))
