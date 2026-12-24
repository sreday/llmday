#!/usr/bin/env python3
"""Stops a sheet with people's email addresses or phone numbers BEFORE it is pushed (2026-12-24).

The deploy cleans the repo's sheets after an upload (scrub_csv.py --in-place), but by then the address is in the public
history. This looks at every version of every _db/*.csv in the commits about to go out, with scrub_csv.py's own rules, and
says no when one holds a contact column or an address in a cell. It prints file names and counts, never the details.

  .githooks/pre-push runs it by itself. Turn the hook on once per clone:   git config core.hooksPath .githooks
  python _build/check_sheets.py              the sheets as they are in this folder now
  python _build/check_sheets.py a.csv ...    these files
It cannot see files uploaded on github.com: take the email column out before "Add files via upload".
"""
import csv
import glob
import io
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "_build"))
from scrub_csv import DOX, scrub  # noqa: E402

SHEET = re.compile(r"(^|/)_db/[^/]+\.csv$")
FROZEN = re.compile(r"(^|/)202[234]-")      # the sreday events of 2022-2024 are never touched
NONE = "0" * 40


def git(*args, text_in=None):
    r = subprocess.run(["git", "-C", ROOT] + list(args), input=text_in, capture_output=True)
    if r.returncode:
        raise RuntimeError("git %s failed" % args[0])
    return r.stdout


def private(data):
    """-> (contact columns, cells with an address or a phone number) of a sheet given as bytes."""
    text = data.decode("utf-8-sig", errors="replace")
    head = next(csv.reader(io.StringIO(text.replace("\0", ""), newline="")), [])
    clean = next(csv.reader(io.StringIO(scrub(text).replace("\0", ""), newline="")), [])
    return len(head) - len(clean), len(DOX.findall(text))


def pushed(lines):
    """Every sheet version in the commits a push would send: git's own "<ref> <sha> <remote ref> <remote sha>" lines."""
    seen = {}
    for line in lines:
        part = line.split()
        if len(part) != 4 or part[1] == NONE:
            continue
        out = git("rev-list", "--objects", part[1], "--not", "--remotes").decode("utf-8", errors="replace")
        for row in out.splitlines():
            sha, _, path = row.partition(" ")
            if SHEET.search(path) and not FROZEN.search(path):
                seen[(sha, path)] = 1
    for sha, path in seen:
        yield path, git("cat-file", "blob", sha)


def main(argv):
    if argv[:1] == ["--pre-push"]:
        sheets = pushed(sys.stdin.read().splitlines())
    else:
        paths = argv or [p for p in glob.glob(os.path.join(ROOT, "*", "_db", "*.csv")) + glob.glob(os.path.join(ROOT, "past", "*", "_db", "*.csv"))
                         if not FROZEN.search(os.path.relpath(p, ROOT).replace(os.sep, "/"))]
        sheets = ((p, open(p, "rb").read()) for p in paths)
    bad = 0
    for path, data in sheets:
        cols, cells = private(data)
        if cols or cells:
            bad += 1
            print("%s: %d contact column(s), %d address(es) or phone number(s)" % (path, cols, cells), file=sys.stderr)
    if bad:
        print("\nNot sent: a sheet holds private details, and this repo is public.\n"
              "Clean it:  python _build/scrub_csv.py --in-place <the file>\n"
              "Then put the clean file in the SAME commit (git commit --amend, or a fresh commit without the old one):\n"
              "a second commit on top would still publish the first.", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
