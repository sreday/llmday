#!/usr/bin/env python3
""" Move finished events into past/ (Marek 2026-10-17): the repo's front page lists only upcoming and running events.

`make archive` moves every top-level event that is over, `make archive DRY=1` only lists them. The daily build
does the same on its own (Marek 2026-12-01: events move to past/ as they finish), with --mark-after: the
event's metadata.yml says event_state: after before it moves, so the file matches what the site shows. Over = the same rule
as _event_over() in _event_template/_build/generate.py: event_state "after", or 24 h past the event's last day in
its own timezone. A past event keeps every feature - it is still built on every deploy and can be edited in place
(talks.csv, videos, metadata toggles) - and its URL does not change: the root Makefile builds all events side by side
in .build/, so nothing inside an event folder depends on where it lives. """
import datetime
import glob
import os
import re
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def event_over(folder, meta):
    if str(meta.get('event_state') or '').strip() == 'after':
        return True
    if int(folder[:4]) < datetime.date.today().year:      # 2022-2023 folders predate start_time / event_state
        return True
    try:
        start = datetime.datetime.fromisoformat(str(meta.get('start_time') or ''))
    except ValueError:
        return False
    tz = start.tzinfo or datetime.timezone.utc
    try:
        days = max(1, int(meta.get('days') or 1))
    except (TypeError, ValueError):
        days = 1
    ends = datetime.datetime.combine(start.date() + datetime.timedelta(days=days), datetime.time(0, 0), tz)
    return datetime.datetime.now(tz) >= ends + datetime.timedelta(hours=24)


def mark_after(meta_path):
    """event_state: after in metadata.yml, every other byte kept."""
    raw = open(meta_path, 'rb').read().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    out, hit = [], False
    for line in raw.splitlines(keepends=True):
        if re.match(r'event_state\s*:', line):
            line, hit = 'event_state: after' + nl, True
        out.append(line)
    if not hit:
        out.append(('' if raw.endswith(('\n', '\r')) or not raw else nl) + 'event_state: after' + nl)
    with open(meta_path, 'wb') as f:
        f.write(''.join(out).encode('utf-8'))


def twin_folders():
    """PEC's twins (twins.yml): llmday archives them and twin sync moves PEC's copy after it, so they are left alone here."""
    p = os.path.join(ROOT, 'twins.yml')
    if not os.path.exists(p):
        return set()
    with open(p, encoding='utf-8') as f:
        rows = yaml.safe_load(f) or []
    return {str(r.get('folder') or r.get('source') or '') for r in rows if isinstance(r, dict)}


def fold_strays(dry):
    """A late upload into an archived event's old path (web upload, a tool's cached path) recreates a top-level
    folder with no metadata.yml next to its past/ twin, and the Makefile then stops every build. Its files are the
    newer ones: move them into past/<folder>, overwriting."""
    moved = []
    for d in sorted(glob.glob(os.path.join(ROOT, '20*'))):
        folder = os.path.basename(d)
        if not os.path.isdir(d) or os.path.exists(os.path.join(d, 'metadata.yml')):
            continue
        if not os.path.exists(os.path.join(ROOT, 'past', folder, 'metadata.yml')):
            continue
        files = subprocess.run(['git', 'ls-files', '-z', folder], cwd=ROOT, capture_output=True, check=True).stdout.split(b'\0')
        files = [f.decode() for f in files if f]
        print(('would fold' if dry else 'folding') + ' %d late file(s) from %s into past/%s' % (len(files), folder, folder))
        if dry:
            continue
        for f in files:
            dst = 'past/' + f
            os.makedirs(os.path.dirname(os.path.join(ROOT, dst)), exist_ok=True)
            subprocess.run(['git', 'mv', '-f', f, dst], cwd=ROOT, check=True)
        subprocess.run(['git', 'add', '-A', '--', 'past/' + folder], cwd=ROOT, check=True)
        for root, dirs, names in os.walk(d, topdown=False):   # the Makefile stops on any folder left at the top
            if not names and not os.listdir(root):
                os.rmdir(root)
        moved.append(folder)
    return moved


def main():
    dry = '--dry-run' in sys.argv
    mark = '--mark-after' in sys.argv
    fold_strays(dry)
    twins = twin_folders()
    over = []
    for meta_path in sorted(glob.glob(os.path.join(ROOT, '20*', 'metadata.yml'))):
        with open(meta_path, encoding='utf-8') as f:
            meta = yaml.safe_load(f) or {}
        folder = os.path.basename(os.path.dirname(meta_path))
        if folder in twins:
            continue
        if event_over(folder, meta):
            over.append(folder)
    if not over:
        print('Nothing to archive: every top-level event is upcoming or running.')
        return
    for folder in over:
        if os.path.exists(os.path.join(ROOT, 'past', folder)):
            sys.exit('%s is both at the top and in past/ - move its new files into past/%s first' % (folder, folder))
    for folder in over:
        print(('would move' if dry else 'moving') + ' %s -> past/%s' % (folder, folder))
        if not dry:
            if mark:
                mark_after(os.path.join(ROOT, folder, 'metadata.yml'))
            os.makedirs(os.path.join(ROOT, 'past'), exist_ok=True)
            subprocess.run(['git', 'mv', folder, 'past/' + folder], cwd=ROOT, check=True)
            subprocess.run(['git', 'add', '-A', '--', 'past/' + folder], cwd=ROOT, check=True)
    if not dry:
        print('Moved %d event(s). Commit and push; the URLs stay the same.' % len(over))


if __name__ == '__main__':
    main()
