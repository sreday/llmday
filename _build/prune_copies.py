#!/usr/bin/env python3
"""Unused copies out of the event folders, just before the site is published.

Every event's build copies the whole sponsor library into <event>/sponsors/ (cp -r ../sponsors static), and the image
step adds a WebP next to each PNG: 288 files and 6 MB per event, of which a page of that event names about 70. On
SREday that was 291 MB of a 1.8 GB upload for 6 MB of pictures (2026-12-12). This removes, from the built site only,
the copies no page of the event mentions. The root /sponsors/ library is never touched, and the repo is not changed.

A copy stays when its name without the extension appears anywhere in the event's own pages, styles, scripts or data
(case ignored, plain or URL-encoded): that also keeps names a script puts together at run time from a list. When in
doubt it stays. Also dropped: <event>/assets/scss (style sources, which no browser loads).

  python3 _build/prune_copies.py static [--dry-run]
"""
import os, re, shutil, sys, urllib.parse
from concurrent.futures import ProcessPoolExecutor

TEXT = {'html', 'css', 'js', 'json', 'xml', 'txt', 'yml', 'yaml', 'csv', 'webmanifest', 'svg', 'md'}
EVENT = re.compile(r'^20\d\d-')


def event_text(folder):
    parts = []
    for root, dirs, files in os.walk(folder):
        if os.path.relpath(root, folder).replace(os.sep, '/').startswith(('sponsors', 'assets/scss', 'assets/plugins')):
            continue
        for name in files:
            if name.rsplit('.', 1)[-1].lower() in TEXT:
                try:
                    with open(os.path.join(root, name), encoding='utf-8', errors='replace') as f:
                        parts.append(f.read())
                except OSError:
                    pass
    return '\n'.join(parts).lower()


def unused(folder):
    """The sponsor copies of one event that none of its files name (None: not a built event, left alone).
    Read-only, so the events are looked at side by side (4 cores: ~30 s -> ~8 s on SREday, 2026-12-13)."""
    lib = os.path.join(folder, 'sponsors')
    if not os.path.isdir(lib):
        return None
    text = event_text(folder)
    if len(text) < 20000:   # a page set this small is not a built event: leave it alone
        return None
    found, keep, drop = {}, 0, []
    for root, _, files in os.walk(lib):
        for name in files:
            stem = name.rsplit('.', 1)[0].lower()
            if stem not in found:   # x.png and x.webp ask the same question once
                found[stem] = len(stem) < 3 or stem in text or urllib.parse.quote(stem).lower() in text
            if found[stem]:
                keep += 1
            else:
                drop.append(os.path.join(root, name))
    return keep, drop


def main():
    site = sys.argv[1]
    dry = '--dry-run' in sys.argv
    gone = freed = kept = 0
    events = [ev for ev in sorted(os.listdir(site))
              if EVENT.match(ev) and os.path.isfile(os.path.join(site, ev, 'index.html'))]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        verdicts = list(pool.map(unused, [os.path.join(site, ev) for ev in events]))
    for ev, verdict in zip(events, verdicts):   # in name order, as before: the guard below sees the same counts
        folder = os.path.join(site, ev)
        scss = os.path.join(folder, 'assets', 'scss')
        if os.path.isdir(scss):
            for root, _, files in os.walk(scss):
                for name in files:
                    gone += 1
                    freed += os.path.getsize(os.path.join(root, name))
            if not dry:
                shutil.rmtree(scss)
        if verdict is None:
            continue
        keep, drop = verdict
        kept += keep
        for path in drop:
            gone += 1
            freed += os.path.getsize(path)
            if not dry:
                os.remove(path)
        if kept == 0 and drop:
            raise SystemExit('prune_copies: %s would lose every sponsor picture - stopping, nothing is published like this' % ev)
    print('Unused copies: %d files, %d MB out of the event folders (%d sponsor copies kept)' % (gone, freed >> 20, kept))


if __name__ == '__main__':
    main()
