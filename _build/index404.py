#!/usr/bin/env python3
"""The page lists of /404-index.json, filled in once every event is built (2026-12-13).

The home build writes /404-index.json (home/_build/generate.py): the event folders the 404 page may suggest, and the
pages each one built (../<folder>/static/*.html). Under make -j the home build ran while the last finished events
were still building, so their lists came out short (SREday 2026-warsaw-q4 listed 1 page). The root Makefile now
starts the home build as early as it can and runs this afterwards: the same lists, read the same way, when every
event is done. An event kept from the live site (_build/fingerprint.py) was not built: its list comes from
.build/.fp/pages.json, as in the home build. Only "pages" changes; never fails the build.

  python3 _build/index404.py        (from the repo root, after make site)
"""
import glob
import json
import os

PATH = os.path.join("static", "404-index.json")


def main():
    try:
        with open(PATH, encoding="utf-8") as f:
            index = json.load(f)
    except (OSError, ValueError):
        return   # this site has no 404 index
    try:
        with open(os.path.join(".build", ".fp", "pages.json"), encoding="utf-8") as f:
            kept = json.load(f)
    except (OSError, ValueError):
        kept = {}
    pages = index.get("pages") or {}
    for folder in list(pages):
        built = sorted(os.path.basename(p) for p in glob.glob(os.path.join(".build", folder, "static", "*.html"))
                       if os.path.basename(p).lower() != "index.html")
        pages[folder] = built or kept.get(folder, [])
    index["pages"] = pages
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    print("404-index.json: page lists of %d event folders (%d pages)" % (len(pages), sum(len(v) for v in pages.values())))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # the home build's own lists stay
        print("WARN index404: %s: %s" % (type(e).__name__, e))
