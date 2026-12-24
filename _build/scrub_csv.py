#!/usr/bin/env python3
"""Copy an event's talks.csv to the built site with nothing private in it.

The sheet keeps its email column; the repo and the site must not (rule 2026-11-18: nobody gets doxxed on our
sites, not even by themselves). Drops columns with an empty header or one naming an email/phone, and removes any
address or phone number typed into another cell (same pattern as generate.py's undox).
A row whose status is noshow is dropped too (Marek 2026-12-23): who did not turn up is not kept in the repo or on
the site; the sheet keeps the tag.

  python3 _build/scrub_csv.py <in.csv> <out.csv>
  python3 _build/scrub_csv.py --in-place <a.csv> <b.csv> ...   the repo's own sheets (2026-12-03): a web upload that
      brought the sheet's contact column along is cleaned in the repo too, by the deploy, and committed back.
      Prints one line per cleaned file (names and counts only, never the details themselves).
"""
import csv, io, re, sys

DOX = re.compile(r"(?:mailto:)?[\w.+'-]+@[\w-]+(?:\.[\w-]+)+|(?<![\w/=.#-])\+\d[\d ()./-]{7,}\d")
PRIVATE = re.compile(r'^\s*(e-?mail\d*|.*\be-?mail\b.*|phone\d*|mobile|tel|telephone|whatsapp)\s*$', re.I)
NOSHOW = re.compile(r"^\s*no[\s_-]*show\b", re.I)      # the same rule as home/_build/generate.py
_LINE = re.compile(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+$")


def drop_noshow(text):
    """-> (text without the no-show records, how many went). Every other byte stays as it was."""
    if not re.search(r"no[\s_-]*show", text, re.I):
        return text, 0
    lines = _LINE.findall(text)
    if not lines:
        return text, 0
    rd = csv.reader(l.replace('\0', '') for l in lines)
    try:
        head = next(rd)
    except (StopIteration, csv.Error):
        return text, 0
    cols = [h.strip().lower().lstrip(chr(0xFEFF)) for h in head]
    if 'status' not in cols:
        return text, 0
    si, start, keep, gone = cols.index('status'), rd.line_num, [], 0
    keep.append(''.join(lines[:start]))
    try:
        for rec in rd:
            raw = ''.join(lines[start:rd.line_num]); start = rd.line_num
            if si < len(rec) and NOSHOW.match(rec[si]):
                gone += 1
            else:
                keep.append(raw)
    except csv.Error:
        return text, 0   # not a sheet we understand: leave it alone
    keep.append(''.join(lines[start:]))
    return (''.join(keep), gone) if gone else (text, 0)


def scrub(text):
    text = drop_noshow(text)[0]
    rows = list(csv.reader(io.StringIO(text.replace('\0', ''), newline='')))
    if not rows:
        return text
    head = rows[0]

    def mostly_addresses(i):   # an unnamed column is dropped only when it holds contact details
        vals = [r[i] for r in rows[1:] if i < len(r) and r[i].strip()]
        return bool(vals) and sum(bool(DOX.search(v)) for v in vals) * 2 >= len(vals)
    keep = [i for i, h in enumerate(head) if not PRIVATE.search(h) and (h.strip() or not mostly_addresses(i))]
    if len(keep) == len(head) and not DOX.search(text):
        return text   # nothing private: the file goes out byte for byte
    out = io.StringIO(newline='')
    w = csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n')
    for r in rows:
        w.writerow([DOX.sub('', r[i]) if i < len(r) else '' for i in keep])
    return out.getvalue()


if __name__ == '__main__':
    if sys.argv[1] == '--in-place':
        for path in sys.argv[2:]:
            with open(path, encoding='utf-8-sig', newline='') as f:
                text0 = f.read()
            text, gone = drop_noshow(text0)
            clean = scrub(text)
            if clean != text0:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(clean)
                if gone:
                    print("scrub_csv: %d no-show row(s) removed from %s" % (gone, path))
                if clean != text:
                    print("scrub_csv: private details removed from %s (%d column(s), %d cell value(s))" % (
                        path, len(text.split('\n', 1)[0].split(',')) - len(clean.split('\n', 1)[0].split(',')), len(DOX.findall(text))))
        sys.exit(0)
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding='utf-8-sig', newline='') as f:   # newline='': keep CRLF files CRLF
        text = f.read()
    with open(dst, 'w', encoding='utf-8', newline='') as f:
        f.write(scrub(text))
