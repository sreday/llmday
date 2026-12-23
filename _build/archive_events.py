#!/usr/bin/env python3
""" Move finished events into past/ (Marek 2026-10-17): the repo's front page lists only upcoming and running events.

`make archive` moves every top-level event that is over, `make archive DRY=1` only lists them. The daily build
does the same on its own (Marek 2026-12-01: events move to past/ as they finish), with --mark-after: the
event's metadata.yml says event_state: after before it moves, so the file matches what the site shows. Over = the site's one
rule, event_time.py: event_state "after", or 24 h past the event's last day in its own timezone. The rest of the paperwork goes with it (Marek 2026-12-23), also for an event somebody moved by hand: its
entry in home/metadata.yml goes from `events` to the top of `events_past`, and a 2025+ event already in past/ says after. A past event keeps every feature - it is still built on every deploy and can be edited in place
(talks.csv, videos, metadata toggles) - and its URL does not change: the root Makefile builds all events side by side
in .build/, so nothing inside an event folder depends on where it lives. """
import datetime
import glob
import os
import re
import subprocess
import sys

import yaml

import event_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def event_over(folder, meta):
    if event_time.ends(meta) is None and int(folder[:4]) < datetime.date.today().year:   # 2022-2023 folders predate start_time
        return True
    return event_time.over(meta)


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


def read_meta(folder):
    for base in ('', 'past'):
        p = os.path.join(ROOT, base, folder, 'metadata.yml')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
    return None


def home_lists(dry):
    """home/metadata.yml: the entries of finished events go from `events` to the top of `events_past`, latest first. Moved as
    text, so comments and every other byte stay. The home page shows them that way already; others read the lists as they
    are written: the invitation letter, conf42.com/brands, cfp.ninja. When in doubt nothing is written."""
    def folder_of(entry):
        return str((entry or {}).get('url') or '').strip('./').rstrip('/')
    path = os.path.join(ROOT, 'home', 'metadata.yml')
    raw = open(path, 'rb').read().decode('utf-8')
    lines = raw.splitlines(keepends=True)
    keys = [i for i, l in enumerate(lines) if re.match(r'[A-Za-z_][\w-]*\s*:', l)] + [len(lines)]
    span = {re.match(r'[\w-]+', lines[a]).group(0): (a, b) for a, b in zip(keys, keys[1:])}
    old = yaml.safe_load(raw) or {}
    if not old.get('events') or not {'events', 'events_past'} <= span.keys():
        return []
    a, b = span['events']
    item = re.compile(r'(\s*)-\s')
    indent = next((item.match(l).group(1) for l in lines[a + 1:b] if item.match(l)), None)
    starts = [i for i in range(a + 1, b) if item.match(lines[i]) and item.match(lines[i]).group(1) == indent]
    if len(starts) != len(old['events']):
        print('home/metadata.yml: the events list is not one entry per "- name:", left as it is')
        return []
    moves = []
    for n, entry in enumerate(old['events']):
        folder = folder_of(entry)
        meta = read_meta(folder) if re.match(r'20\d\d-', folder) else None
        if meta is None or not event_over(folder, meta):
            continue
        end = starts[n + 1] if n + 1 < len(starts) else b
        while end > starts[n] + 1 and re.match(r'\s*(#.*)?$', lines[end - 1]):       # what stands above the next entry is the next one's
            end -= 1
        gap = end
        while gap < b and not lines[gap].strip():
            gap += 1
        moves.append((str(meta.get('start_time') or ''), n, starts[n], end, gap, folder))
    if not moves:
        return []
    moves.sort(reverse=True)
    names = [m[5] for m in moves]
    print(('would move' if dry else 'moving') + ' in home/metadata.yml, events -> events_past: ' + ', '.join(names))
    if dry:
        return names
    nl = '\r\n' if '\r\n' in raw else '\n'
    gone = {i for m in moves for i in range(m[2], m[4])}
    there = {folder_of(e) for e in old.get('events_past') or []}      # somebody wrote it into events_past already: it only leaves `events`
    moves = [m for m in moves if m[5] not in there]
    left = [e for e in old['events'] if folder_of(e) not in names]
    pa, pb = span['events_past']
    out = []
    for i, line in enumerate(lines):
        if i in gone:
            continue
        out.append(re.sub(r':\s*(\[\s*\]|null|~)(?=\s|$)', ':', line, count=1) if i == pa else line)      # "events_past: []" opens up
        if i == pa:
            for m in moves:
                block = lines[m[2]:m[3]]
                out += [nl] + block[:-1] + [block[-1].rstrip('\r\n') + nl]
            if pa + 1 < pb and lines[pa + 1].strip():
                out.append(nl)
    new = ''.join(out)
    got = yaml.safe_load(new) or {}
    want = dict(old, events=left or None,
                events_past=[old['events'][m[1]] for m in moves] + (old.get('events_past') or []))
    if got != want:
        print('home/metadata.yml: moving the entries would change something else, left as it is')
        return []
    with open(path, 'wb') as f:
        f.write(new.encode('utf-8'))
    subprocess.run(['git', 'add', '--', 'home/metadata.yml'], cwd=ROOT, check=True)
    return names


def past_states(dry, twins):
    """An event that reached past/ another way (moved by hand) and still says before or active: after. 2024 and older stay as they are."""
    for meta_path in sorted(glob.glob(os.path.join(ROOT, 'past', '20*', 'metadata.yml'))):
        folder = os.path.basename(os.path.dirname(meta_path))
        if folder in twins or int(folder[:4]) < 2025:
            continue
        with open(meta_path, encoding='utf-8') as f:
            meta = yaml.safe_load(f) or {}
        if str(meta.get('event_state') or '').strip() in ('before', 'active') and event_over(folder, meta):
            print(('would mark' if dry else 'marking') + ' past/%s as after' % folder)
            if not dry:
                mark_after(meta_path)
                subprocess.run(['git', 'add', '--', 'past/%s/metadata.yml' % folder], cwd=ROOT, check=True)


def main():
    dry = '--dry-run' in sys.argv
    mark = '--mark-after' in sys.argv
    fold_strays(dry)
    twins = twin_folders()
    for step in (home_lists, lambda d: past_states(d, twins)):
        try:
            step(dry)
        except Exception as e:                # paperwork: a file it cannot read never stops the folders from moving or the site from building
            print('left as it is, %s: %s' % (type(e).__name__, ' '.join(str(e).split())[:200]))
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
