"""One count for every page (2026-12-15, Marek: "real numbers, following the same logic everywhere").

Used by the home stat band, the /sponsor/ page and llms.txt (aeo_home.sponsor_facts) and the /sponsorship prospectus.
Only finished events count: an event is finished when its start_time is before today (event_state "after" when it
has no start_time). Speakers are people (duos split) from live lineup rows; attendees are each event's own figure.
"""
import csv
import datetime
import glob
import os
import re

import yaml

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
    return "keynote" in s or "confirmed" in s or bool(re.search(r"\b(workshop|talk)\b", s))


def _country(folder, meta):
    city = re.sub(r"-q\d+$", "", re.sub(r"^\d{4}-", "", folder))
    if city in CITY_COUNTRY:
        return CITY_COUNTRY[city]
    last = str(meta.get("location_string") or "").split(",")[-1].strip()
    return COUNTRY.get(last.lower(), last)


def site_stats(root=".."):
    """{"events", "cities", "countries", "speakers", "talks", "videos", "attendees"} over finished events."""
    today = datetime.date.today().isoformat()
    seen, cities, countries, speakers = set(), set(), set(), set()
    talks = videos = attendees = 0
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
        start = str(meta.get("start_time") or "")[:10]
        done = (start < today) if start else str(meta.get("event_state") or "") == "after"
        if not done:
            continue
        seen.add(folder)
        online = "online" in folder or str(meta.get("city_name") or "").strip().lower() == "online"
        if meta.get("city_name") and not online:
            cities.add(str(meta["city_name"]).strip())
        c = _country(folder, meta)
        if c and not online and c.lower() != "online":
            countries.add(c)
        try:
            attendees += int(re.sub(r"[^\d]", "", str(meta.get("attendees") or "0")) or 0)
        except ValueError:
            pass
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
            "talks": talks, "videos": videos, "attendees": attendees,
            "country_list": sorted(countries), "city_list": sorted(cities)}


def round_speakers(n):                                   # the band's own rounding: to the nearest 10, never 0
    rem = n % 10
    return max(10, (n - rem) if rem <= 4 else (n + 10 - rem))


def round_attendees(n):                                  # to the nearest 100
    rem = n % 100
    return (n + 100 - rem) if rem >= 50 else (n - rem)
