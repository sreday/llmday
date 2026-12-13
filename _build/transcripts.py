#!/usr/bin/env python3
"""Talk transcripts on the talk pages, folded away under the video (2026-12-12).

Marek: "put them for all published talks ... so that people can't read them but the robots can read and reference
them". Search engines and AI assistants read a page's raw HTML; a visitor sees one small, closed "Transcript" line
under the video and has to open it on purpose. The text is never invisible (display:none, off-screen, served to bots
only): Google treats hidden text and bot-only content as spam and can drop the whole site, so a closed <details> is
the form that is allowed. Conf42 is the brand that shows transcripts openly; here they stay quiet.

Where the text comes from: <event>/_db/transcripts/<YouTube id>.txt, one paragraph per line as
"<seconds><TAB><text>"; lines starting with # are notes. The LIVE factory writes them (live_factory/sitetext.py)
as soon as the video is uploaded, and its backfill from YouTube's captions for older talks. Matching is by YouTube id,
so a page that shows the same video on two brands (PEC London mirrors LLMday London) gets the same text.

A page gets a transcript only when it shows exactly one video and that video is out: while the release waits
(talk.video_waiting, the "vr-after" wrapper) nothing is added, and the next build after the release adds it.

  python3 _build/transcripts.py <event>/_db/transcripts static/<event>

The page's VideoObject JSON-LD (generate.py) also gets the transcript text (capped) and its language.

Run by the root Makefile for every event it builds; no folder = nothing to do. Never fails the build.
Identical in the SREday, LLMday, PLATFORMday and PEC repos.
"""
import glob
import html
import json
import os
import re
import sys

EMBED = re.compile(r'youtube(?:-nocookie)?\.com/embed/([A-Za-z0-9_-]{11})')
MARK = 'class="tx-fold"'
# a speaker reading out an address or a number on stage still never lands on the site (no-dox rule, 2026-11-18)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d[\d ()-]{8,}\d(?![\w.])")


def scrub(text):
    def phone(m):
        groups = re.findall(r"\d+", m.group(0))
        if sum(len(g) for g in groups) < 10 or all(re.fullmatch(r"(?:19|20)\d\d", g) for g in groups):
            return m.group(0)                          # years, versions, short numbers: not a phone number
        return "[number]"
    return PHONE.sub(phone, EMAIL.sub("[address]", text))


def clock(s):
    s = int(s)
    h, m, sec = s // 3600, s % 3600 // 60, s % 60
    return "%d:%02d:%02d" % (h, m, sec) if h else "%d:%02d" % (m, sec)


def read(path):
    out, lang = [], "en"
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if line.startswith("#"):
                m = re.match(r"#\s*lang(?:uage)?\s*:\s*([A-Za-z-]+)", line)
                if m:
                    lang = m.group(1)
                continue
            t, _, text = line.partition("\t")
            try:
                t = float(t)
            except ValueError:
                t, text = None, line
            text = scrub(text).strip()
            if text:
                out.append((t, text))
    return out, lang


def block(video_id, paras, lang):
    rows = []
    for t, text in paras:
        stamp = ('<a href="https://youtu.be/%s?t=%d" style="color:inherit;opacity:.6;text-decoration:none;'
                 'font-variant-numeric:tabular-nums;">%s</a> ' % (video_id, int(t), clock(t))) if t is not None else ""
        rows.append("<p style=\"margin:0 0 .6em;\">%s%s</p>" % (stamp, html.escape(text, quote=False)))
    return (
        '\n<details %s style="margin:.25rem .75rem .5rem;font-size:.75rem;color:#8a919c;">'
        '<summary style="cursor:pointer;opacity:.75;">Transcript</summary>'
        '<div lang="%s" style="max-height:20rem;overflow:auto;margin-top:.5rem;font-size:.85rem;line-height:1.55;">'
        "%s</div></details>\n" % (MARK, html.escape(lang), "".join(rows)))


LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
LD_CHARS = 20000                                       # as Conf42's TRANSCRIPT_LD_CHARS


def add_to_video_ld(s, paras, lang):
    """The page's VideoObject (generate.py _talk_video_ld) gets the transcript text and its language (2026-12-13)."""
    def put(m):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if not isinstance(data, dict) or data.get("@type") != "VideoObject" or "transcript" in data:
            return m.group(0)
        data["transcript"] = re.sub(r"\s+", " ", " ".join(text for _, text in paras)).strip()[:LD_CHARS]
        data["inLanguage"] = lang
        return m.group(1) + json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/") + m.group(3)
    return LD.sub(put, s)


def inject(page, folder):
    with open(page, encoding="utf-8") as f:
        s = f.read()
    if MARK in s:
        return None
    ids = {m.group(1) for m in EMBED.finditer(s)}
    if len(ids) != 1:                                  # the event page, a playlist, no video: not a talk page
        return None
    vid = ids.pop()
    src = os.path.join(folder, vid + ".txt")
    if not os.path.exists(src):
        return None
    at = EMBED.search(s).start()
    if "vr-after" in s[max(0, at - 700):at]:           # the video waits for its release: so does the transcript
        return None
    end = s.find("<!--//card-->", at)                  # the talk card's body closes right after the video
    close = s.rfind("</div>", at, end) if end > 0 else -1
    if close < 0 or s[close + 6:end].strip():
        print("transcripts: WARN %s: no place after the video, left as it is" % page)
        return None
    paras, lang = read(src)
    if not paras:
        return None
    s = add_to_video_ld(s[:close] + block(vid, paras, lang) + s[close:], paras, lang)
    with open(page, "w", encoding="utf-8") as f:
        f.write(s)
    return vid


def main(folder, site):
    if not os.path.isdir(folder) or not os.path.isdir(site):
        return 0
    done = []
    for page in sorted(glob.glob(os.path.join(site, "*.html"))):
        try:
            vid = inject(page, folder)
        except Exception as ex:                        # a transcript is never worth a failed deploy
            print("transcripts: WARN %s: %s" % (page, ex))
            continue
        if vid:
            done.append(vid)
    if done:
        print("transcripts: %d talk page(s) in %s" % (len(done), site))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
