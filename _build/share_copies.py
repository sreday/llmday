#!/usr/bin/env python3
"""One shared copy of the template files, just before the site is published.

Every event's build copies the whole template (styles, scripts, fonts, plugins, icons, stock pictures) into
<event>/assets/. The home page's build puts the same files at /assets/. On SREday that was 159 MB of byte-identical
files repeated in 46 event folders (2026-12-12), uploaded again with every publish. This step, on the built site only:

  1. finds the files of <event>/assets/ that are byte for byte the root's /assets/ file of the same path,
  2. points the event's pages and styles at the root copy (assets/css/x.css?v=1 -> /assets/css/x.css?v=1),
  3. removes the event's copy - only when nothing in the event still names it.

A browser then also downloads the template once for the whole site instead of once per event. The repo is not changed,
a file that differs from the root's (an event's own picture or style) is never touched, and when in doubt a copy stays:
it stays when its file name still appears anywhere in the event's pages, styles, scripts or data after step 2 (a
script that names it, a link with the full site address), or when any page elsewhere on the site names the event's copy. Running it twice changes nothing more.

  python3 _build/share_copies.py static [--dry-run]
"""
import filecmp, os, posixpath, re, sys, urllib.parse

EDIT = {'html', 'css', 'webmanifest'}                        # where references are rewritten
TEXT = EDIT | {'js', 'json', 'xml', 'txt', 'yml', 'yaml', 'csv', 'svg', 'md'}   # where a name counts as "still used"
EVENT = re.compile(r'^20\d\d-')
STOP = r'"\'\s)(,<>?#\\`'
# a reference to something under assets/: relative (assets/.., ./assets/.., ../assets/..) or from the site root (/<event>/assets/..)
REF = re.compile(r'(?<![\w./%-])(?P<pre>/20\d\d-[\w-]+/|(?:\.\.?/)*)(?P<path>assets/[^' + STOP + r']+)')
ROOT_REF = re.compile(r'(?<![\w./%-])/assets/[^' + STOP + r']+')
CROSS = re.compile(r'(20\d\d-[\w-]+)/(assets/[^' + STOP + r']+)')
CSS_URL = re.compile(r'url\(\s*(["\']?)([^)"\']+)\1\s*\)')
WORD = re.compile(r'[\w%.+~@-]+')                          # a file name as it stands between slashes, quotes, spaces
ICON = re.compile(r'("src"\s*:\s*")([^"/][^"]*)(")')         # site.webmanifest: icons relative to the manifest itself


def ext(name):
    return name.rsplit('.', 1)[-1].lower() if '.' in name else ''


def read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return ''


def walk(folder):
    for root, dirs, files in os.walk(folder):
        for name in files:
            yield os.path.join(root, name)


def main():
    site = sys.argv[1]
    dry = '--dry-run' in sys.argv
    root_assets = os.path.join(site, 'assets')
    events = [e for e in sorted(os.listdir(site)) if EVENT.match(e) and os.path.isfile(os.path.join(site, e, 'index.html'))]
    if not os.path.isdir(root_assets) or not events:
        print('Shared template files: nothing to do')
        return

    # copies of one event that another part of the site names (a home page card, another event's page): they stay
    named_elsewhere = set()
    for path in walk(site):
        rel = os.path.relpath(path, site).replace(os.sep, '/')
        if ext(path) not in TEXT or rel.startswith('assets/') or '/assets/plugins/' in rel or '/sponsors/' in rel:
            continue
        own = rel.split('/')[0] if EVENT.match(rel) else None
        for m in CROSS.finditer(read(path)):
            if m.group(1) != own:
                named_elsewhere.add(m.group(1) + '/' + urllib.parse.unquote(m.group(2)))

    gone = freed = kept = edited = 0
    for ev in events:
        folder = os.path.join(site, ev)
        same = {}                                             # 'assets/css/x.css' -> size, byte-identical to the root's
        for path in walk(os.path.join(folder, 'assets')):
            rel = os.path.relpath(path, folder).replace(os.sep, '/')
            twin = os.path.join(site, rel)
            if rel.startswith('assets/scss/') or not os.path.isfile(twin):
                continue
            if os.path.getsize(path) == os.path.getsize(twin) and filecmp.cmp(path, twin, shallow=False):
                same[rel] = os.path.getsize(path)
        if not same:
            continue
        texts = {}                                            # every text file of the event that is not itself a shared copy
        for path in walk(folder):
            rel = os.path.relpath(path, folder).replace(os.sep, '/')
            if ext(path) in TEXT and rel not in same and not rel.startswith(('sponsors/', 'assets/scss/')):
                texts[rel] = read(path)
        if sum(len(t) for t in texts.values()) < 20000:       # a page set this small is not a built event: leave it alone
            continue

        # 2. point the references at the root copy
        for rel, text in list(texts.items()):
            if ext(rel) not in EDIT:
                continue
            here = posixpath.dirname(ev + '/' + rel)

            def swap(m):
                pre, path = m.group('pre'), m.group('path')
                target = pre.strip('/') + '/' + path if pre.startswith('/') else posixpath.normpath(posixpath.join(here, pre + path))
                if target.startswith(ev + '/') and urllib.parse.unquote(target[len(ev) + 1:]) in same:
                    return '/' + path
                return m.group(0)
            new = REF.sub(swap, text)
            if ext(rel) == 'css':                             # url(../fonts/x.woff2): relative to the style sheet itself
                def css_url(m):
                    url = m.group(2)
                    if re.match(r'[a-z][a-z0-9+.-]*:|/|#', url, re.I):
                        return m.group(0)
                    bare = re.split(r'[?#]', url, 1)[0]
                    target = posixpath.normpath(posixpath.join(here, urllib.parse.unquote(bare)))
                    if target.startswith(ev + '/assets/') and target[len(ev) + 1:] in same:
                        return 'url(' + m.group(1) + '/' + urllib.parse.quote(target[len(ev) + 1:]) + url[len(bare):] + m.group(1) + ')'
                    return m.group(0)
                new = CSS_URL.sub(css_url, new)
            if ext(rel) == 'webmanifest':
                def icon(m):
                    target = posixpath.normpath(posixpath.join(here, urllib.parse.unquote(m.group(2).split('?')[0])))
                    if target.startswith(ev + '/assets/') and target[len(ev) + 1:] in same:
                        return m.group(1) + '/' + target[len(ev) + 1:] + m.group(3)
                    return m.group(0)
                new = ICON.sub(icon, new)
            if new != text:
                texts[rel] = new
                edited += 1
                if not dry:
                    with open(os.path.join(folder, rel), 'w', encoding='utf-8') as f:
                        f.write(new)

        # 3. a copy goes only when nothing in the event still names it; a copy that stays keeps what it names in turn
        keep = {rel for rel in same if ev + '/' + rel in named_elsewhere}
        words = lambda t: set(WORD.findall(ROOT_REF.sub(' ', t).lower()))   # every file-name-like word left in a text
        left = set()
        for t in texts.values():
            left |= words(t)
        while True:
            more = set()
            for rel in same:
                if rel in keep:
                    continue
                name = posixpath.basename(rel).lower()
                if name in left or urllib.parse.quote(name).lower() in left or not WORD.fullmatch(name):
                    more.add(rel)
            if not more:
                break
            keep |= more
            for rel in more:
                if ext(rel) in TEXT:
                    left |= words(read(os.path.join(folder, rel)))
        for rel, size in same.items():
            if rel in keep:
                kept += 1
                continue
            gone += 1
            freed += size
            if not dry:
                os.remove(os.path.join(folder, rel))
        if not dry:
            for root, dirs, files in os.walk(os.path.join(folder, 'assets'), topdown=False):
                if not os.listdir(root):
                    os.rmdir(root)
    print('Shared template files: %d copies out of %d event folders (%d MB off the site), %d pages and styles now point at /assets/, %d copies stay'
          % (gone, len(events), freed >> 20, edited, kept))


if __name__ == '__main__':
    main()
