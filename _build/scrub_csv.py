#!/usr/bin/env python3
"""Copy an event's talks.csv to the built site with nothing private in it.

The sheet keeps its email column; the repo and the site must not (rule 2026-11-18: nobody gets doxxed on our
sites, not even by themselves). Drops columns with an empty header or one naming an email/phone, and removes any
address or phone number typed into another cell (same pattern as generate.py's undox).

  python3 _build/scrub_csv.py <in.csv> <out.csv>
"""
import csv, io, re, sys

DOX = re.compile(r"(?:mailto:)?[\w.+'-]+@[\w-]+(?:\.[\w-]+)+|(?<![\w/=.#-])\+\d[\d ()./-]{7,}\d")
PRIVATE = re.compile(r'e-?mail|phone|mobile|tel\b', re.I)


def scrub(text):
    rows = list(csv.reader(io.StringIO(text.replace('\0', ''), newline='')))
    if not rows:
        return text
    head = rows[0]
    keep = [i for i, h in enumerate(head) if h.strip() and not PRIVATE.search(h)]
    out = io.StringIO(newline='')
    w = csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n')
    for r in rows:
        w.writerow([DOX.sub('', r[i]) if i < len(r) else '' for i in keep])
    return out.getvalue()


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding='utf-8-sig').read()
    with open(dst, 'w', encoding='utf-8', newline='') as f:
        f.write(scrub(text))
