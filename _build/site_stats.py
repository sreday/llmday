"""One count for every page (2026-12-15, Marek: "real numbers, following the same logic everywhere").

Used by the home stat band, the /sponsor/ page and llms.txt (aeo_home.sponsor_facts) and the /sponsorship prospectus.
Only finished events count: finished = over, by the site's one rule (event_time.py). Speakers are people (duos split) from live lineup rows; attendees are each event's own figure, the
one its page shows once it is over (Luma's "Going"), not the estimate typed in before the event (2026-12-23: the
estimates were added up, so PLATFORMday's home page said 200 where its two events say 110 and 260). Nothing is rounded up.
Countries are the one exception to "finished only": an announced event's country counts too (Marek 2026-12-26: PLATFORMday
said 1 country with London 2027 on the same page).
"""
import csv
import glob
import json
import os
import re

import yaml

import event_time

COUNTRY = {"us": "USA", "usa": "USA", "united states": "USA", "uk": "UK", "united kingdom": "UK", "england": "UK",
           "nl": "Netherlands", "the netherlands": "Netherlands", "deutschland": "Germany", "brasil": "Brazil"}
CITY_COUNTRY = {"london": "UK", "amsterdam": "Netherlands", "san-francisco": "USA", "nyc": "USA", "paris": "France",
                "cologne": "Germany", "munich": "Germany", "campinas": "Brazil", "chennai": "India",
                "bangalore": "India", "lisbon": "Portugal", "barcelona": "Spain", "redmond": "USA", "austin": "USA",
                "seattle": "USA", "warsaw": "Poland", "brussels": "Belgium", "tokyo": "Japan", "berlin": "Germany",
                "zurich": "Switzerland", "dublin": "Ireland", "stockholm": "Sweden", "singapore": "Singapore",
                "sydney": "Australia", "hamburg": "Germany", "katowice": "Poland", "krakow": "Poland",
                "oakland": "USA", "boston": "USA", "chicago": "USA", "denver": "USA", "atlanta": "USA", "dallas": "USA",
                "hyderabad": "India", "tel-aviv": "Israel", "montevideo": "Uruguay"}


def _live(status):
    s = str(status or "").strip().lower()
    if re.search(r"\bdraft\b", s):
        return False
    if re.search(r"unconfirm|\bnot\s+(yet\s+)?(confirm|accept|select|attend|coming|speaking|sure)|(?<!not )(declin|reject|cancel|withdr)|no[\s_-]*show", s):
        return False
    return "keynote" in s or "confirmed" in s or bool(re.search(r"\b(workshop|talk)\b", s))


def _country(folder, meta):
    city = re.sub(r"-q\d+$", "", re.sub(r"^\d{4}-", "", folder))
    if city in CITY_COUNTRY:
        return CITY_COUNTRY[city]
    last = str(meta.get("location_string") or "").split(",")[-1].strip()
    return COUNTRY.get(last.lower(), last)


def _attended(folder, meta, root):
    """(number, is it real) for a finished event, as its own page shows it (FINAL STATS in the event generator, same
    rule): attendees_final in metadata.yml, else Luma's "Going" as that page's build keeps it in .cache/luma-stats, to
    the nearest ten and never under 50. Not known (before Luma, someone else's Luma, in10t): the estimate, not real."""
    going = int(re.sub(r"[^\d]", "", str(meta.get("attendees_final") or "")) or 0)
    evt = str(meta.get("luma_evt") or "").strip()
    if not going and evt.startswith("evt-") and not (meta.get("luma_no_api") or meta.get("in10t_event")):
        try:
            with open(os.path.join(root, ".cache", "luma-stats", "%s-%s.json" % (folder, evt)), encoding="utf-8") as f:
                going = int(json.load(f)["going"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if going > 0:
        return max((going + 5) // 10 * 10, 50), True
    return int(re.sub(r"[^\d]", "", str(meta.get("attendees") or "")) or 0), False


def site_stats(root=".."):
    """{"events", "cities", "countries", "speakers", "talks", "videos", "attendees"} over finished events (countries: announced ones too), and
    "attendees_open": the events counted with their estimate because nobody knows the real number."""
    seen, cities, countries, speakers = set(), set(), set(), set()
    talks = videos = attendees = 0
    attendees_open = []
    for mf in sorted(glob.glob(os.path.join(root, "20*", "metadata.yml")) +
                     glob.glob(os.path.join(root, "past", "20*", "metadata.yml"))):
        folder = os.path.basename(os.path.dirname(mf))
        if folder in seen:
            continue
        try:
            with open(mf, encoding="utf-8") as f:
                meta = yaml.load(f, Loader=yaml.FullLoader) or {}
        except Exception:                                # noqa: BLE001
            continue
        online = "online" in folder or str(meta.get("city_name") or "").strip().lower() == "online"
        c = _country(folder, meta)
        if c and not online and c.lower() != "online":
            countries.add(c)                             # announced events too
        if not event_time.over(meta):
            continue
        seen.add(folder)
        if meta.get("city_name") and not online:
            cities.add(str(meta["city_name"]).strip())
        came, real = _attended(folder, meta, root)
        attendees += came
        if not real:
            attendees_open.append(folder)
        try:
            with open(os.path.join(os.path.dirname(mf), "_db", "talks.csv"), encoding="utf-8", errors="replace") as f:
                rows = list(csv.DictReader(f))
        except Exception:                                # noqa: BLE001
            rows = []
        for r in rows:
            if not _live(r.get("status")):
                continue
            talks += 1
            if str(r.get("YouTube") or "").strip().startswith("http"):
                videos += 1
            for n in re.split(r"\s*&\s*|\s*,\s*|\s+and\s+", str(r.get("name") or r.get("Name") or "")):
                if n.strip() and not n.strip().startswith("_"):
                    speakers.add(n.strip().lower())
    return {"events": len(seen), "cities": len(cities), "countries": len(countries), "speakers": len(speakers),
            "talks": talks, "videos": videos, "attendees": attendees, "attendees_open": attendees_open,
            "country_list": sorted(countries), "city_list": sorted(cities)}


# What the event generators call before they print a total (/sponsorship). They rounded to the nearest 10 and 100, so 39
# speakers read "40"; since 2026-12-23 every page shows the count itself.
def round_speakers(n):
    return n


def round_attendees(n):
    return n
