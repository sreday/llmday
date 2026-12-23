#!/usr/bin/env python3
"""Finished events are not rebuilt when nothing they are made of has changed (2026-12-03).

Every push used to rebuild every event, 2022 included. A finished event's pages are a function of a known set of
inputs; this script gives each finished event (the folders in past/) a FINGERPRINT of all of them. The live site
keeps the fingerprint each event folder was built from (/fingerprints.json on gh-pages). Same fingerprint as live =
the folder on gh-pages is kept exactly as it is: not generated, not optimised, not hashed, not uploaded (git carries
a folder over by its id; its files are never downloaded). Upcoming events and the home page are always rebuilt.

What is in a fingerprint (anything missing here would be a stale page, so the list errs on the side of rebuilding):
  event     the event's own folder, generator copy included (its git tree id)
  shared:*  every root item events read: about/sponsorship/partners yaml, sponsors/, _assets/, panoramas/, photos/,
            ambassadors/, home/metadata.yml, home/assets, home/_db sponsors + ambassadors, the Makefile, the build
            scripts that post-process pages, requirements.txt, the workflow. A root item this script does not know
            is treated as an input too (fail open), never as "irrelevant".
  siblings  what events read from each other (totals, timeline, first-in-city): every event's metadata.yml and the
            name / company / status of every talk, plus the list of folders
  photos    the headshot file of each of its talks
  clock     which events have started (timeline, "next event"), whether the event's talk videos are open, and, for 45 days
            after it, the event's age in days (CFP and other date-driven switches)
  luma      the final attendee numbers kept in .cache/luma-stats (shown on every event's timeline)
Not in it: answers of outside services for a finished event (Luma free/paid) - the nightly build refreshes those.

Guard rails: the nightly scheduled build, a build with "Rebuild from scratch" ticked, a commit message containing
[full], and any build that starts with modified tracked files rebuild everything. A full build also REFEREES: each
event whose fingerprint equals the live one is compared with the live folder, and a difference is reported in the
run summary as a reuse bug (the fresh output is what gets deployed). REUSE_EVENTS at the top of the workflow:
'true' reuses, 'shadow' only reports what it would have reused (and referees), 'false' switches all of this off.

  python3 _build/fingerprint.py plan      before the build: fingerprints, the reuse list (.build/.fp/plan.json)
  python3 _build/fingerprint.py finish    after the build: static/fingerprints.json for the new live site
  python3 _build/fingerprint.py graft     in the deploy (GIT_DIR / index set): reused folders into the new tree
  python3 _build/fingerprint.py referee <old commit> <new tree>    in the deploy: compare, report
  python3 _build/fingerprint.py unchanged <old commit> <new tree>  in the deploy: exit 0 = only build stamps differ, not pushed
Never fails the deploy: on any error it prints a WARN and nothing is reused.
"""
import csv
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

V = "1"   # bump to drop every stored fingerprint (all finished events rebuild once)
STATE = os.path.join(".build", ".fp")
PLAN = os.path.join(STATE, "plan.json")
# root items no finished event's page is made of (speakers/ is covered photo by photo; hello decks are for
# upcoming events only). Everything else at the root counts as an input.
IGNORED_ROOT = {"past", "speakers", "hello-deck", "live-factory", "_event_template", ".claude", ".gitignore",
                ".headshots-inbox-sha", "README.md", "CLAUDE.md", "sync.sh", "twins.yml", "home", "_build", ".github"}
BUILD_SCRIPTS = ("optimize_images.py", "og_images.py", "rewrite_assets.py", "render_teasers.py", "scrub_csv.py",
                 "transcripts.py", "fingerprint.py", "requirements.txt", "event_time.py",
                 # the deploy steps that also change event folders (2026-12-13, before reuse went live)
                 "prune_copies.py", "share_copies.py", "file_sites.py")
HOME_INPUTS = ("metadata.yml", "assets")
HOME_DB = ("sponsors.csv", "ambassadors.csv")
VOLATILE = ("sitemap.xml",)   # carries the build's time in older generators: not a difference worth reporting


def git(*args, env=None, check=True, inp=None):
    r = subprocess.run(("git",) + args, capture_output=True, env=env, input=inp)
    if check and r.returncode:
        raise RuntimeError("git %s: %s" % (" ".join(args[:2]), r.stderr.decode("utf-8", "replace").strip()[:300]))
    return r.stdout.decode("utf-8", "surrogateescape")


def pages_git(*args, **kw):
    """git on the throwaway copy of gh-pages (PAGES_GIT_DIR): only its folder ids are there, no file contents."""
    env = dict(os.environ, GIT_DIR=os.environ["PAGES_GIT_DIR"])
    env.pop("GIT_WORK_TREE", None)
    return git(*args, env=env, **kw)


def ls_tree(ref, env=None):
    """{name: (type, id)} of one folder of a commit or tree; {} when it does not exist."""
    if env is not None:
        env = dict(env)
        env.pop("GIT_WORK_TREE", None)
    out = {}
    for entry in git("ls-tree", "-z", ref, env=env, check=False).split("\0"):
        meta, _, name = entry.partition("\t")
        parts = meta.split()
        if len(parts) == 3:
            out[name] = (parts[1], parts[2])
    return out


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8", "surrogateescape")).hexdigest()[:16]


def talks(path):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error):
        return None


def start_date(path):
    try:
        with open(path, encoding="utf-8") as f:
            m = re.search(r"^start_time:\s*['\"]?(\d{4}-\d{2}-\d{2})", f.read(), re.M)
        return m.group(1) if m else ""
    except OSError:
        return ""


def videos_open(path):
    """Whether an event's talk videos are open by now (event_time.py): the first build after that moment writes its pages anew."""
    import event_time
    with open(path, encoding="utf-8") as f:
        at = event_time.videos_at(dict(re.findall(r"^(start_time|video_release):[ \t]*['\"]?([^'\"#\n]*)", f.read(), re.M)))
    return at is None or datetime.datetime.now(datetime.timezone.utc) >= at


def compute():
    """{event in past/: {"fp": ..., "parts": {...}}} from the checked-out commit."""
    root = ls_tree("HEAD")
    past = {n: v for n, v in ls_tree("HEAD:past").items() if n.startswith("20") and v[0] == "tree"}
    top = {n: v for n, v in root.items() if n.startswith("20") and v[0] == "tree"}
    shared = {}
    for name, (_, oid) in root.items():
        if name in IGNORED_ROOT or name.startswith("20"):
            continue
        shared[name] = oid
    home = ls_tree("HEAD:home")
    for name in HOME_INPUTS:
        shared["home/" + name] = home.get(name, ("", "none"))[1]
    home_db = ls_tree("HEAD:home/_db")
    for name in HOME_DB:
        shared["home/_db/" + name] = home_db.get(name, ("", "none"))[1]
    scripts = ls_tree("HEAD:_build")
    for name in BUILD_SCRIPTS:
        shared["_build/" + name] = scripts.get(name, ("", "none"))[1]
    shared["workflow"] = ls_tree("HEAD:.github/workflows").get("static-build.yml", ("", "none"))[1]

    photos = {n: v[1] for n, v in ls_tree("HEAD:speakers").items()}
    today = datetime.datetime.now(datetime.timezone.utc).date()
    siblings, started, rows_of = {}, [], {}
    for folder, base in [(n, n) for n in top] + [(n, "past/" + n) for n in past]:
        meta = ls_tree("HEAD:" + base).get("metadata.yml", ("", "none"))[1]
        rows = talks(os.path.join(base, "_db", "talks.csv"))
        rows_of[folder] = rows or []
        people = None if rows is None else sorted(
            [(r.get("status") or "").strip(), (r.get("name") or r.get("Name") or "").strip(), (r.get("organization") or "").strip()]
            for r in rows)
        siblings[folder] = [meta, people]
        s = start_date(os.path.join(base, "metadata.yml"))
        if s and s < today.isoformat():
            started.append(folder)
    luma = []
    luma_dir = os.path.join(os.environ.get("SITE_CACHE_DIR", ".cache"), "luma-stats")
    if os.path.isdir(luma_dir):
        for name in sorted(os.listdir(luma_dir)):
            with open(os.path.join(luma_dir, name), "rb") as f:
                luma.append([name, hashlib.sha256(f.read()).hexdigest()[:16]])

    out = {}
    for folder, (_, tree) in sorted(past.items()):
        s = start_date(os.path.join("past", folder, "metadata.yml"))
        try:
            age = min((today - datetime.date.fromisoformat(s)).days, 45)
        except ValueError:
            age = -1
        parts = {"event": tree, "siblings": sha(siblings), "luma": sha(luma),
                 "clock": sha([sorted(started), age, videos_open(os.path.join("past", folder, "metadata.yml"))]),
                 "photos": sha(sorted([p, photos.get(p, "missing")] for p in
                                      {(r.get("photo") or "").strip() for r in rows_of[folder]} if p))}
        for k, v in shared.items():
            parts["shared:" + k] = v[:16]
        out[folder] = {"fp": sha([V, parts]), "parts": parts}
    return out


def summary(text):
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")


def why(new, old):
    if not old:
        return "not on the live site yet"
    changed = sorted(k for k in set(new["parts"]) | set(old.get("parts", {})) if new["parts"].get(k) != old.get("parts", {}).get(k))
    names = {"event": "its own files", "siblings": "another event's lineup or metadata", "photos": "a headshot",
             "clock": "the calendar (an event started, or it is under 45 days old)", "luma": "final attendee numbers"}
    return ", ".join(names.get(k, k.replace("shared:", "")) for k in changed) or "fingerprint version"


def plan():
    os.makedirs(STATE, exist_ok=True)
    mode = os.environ.get("REUSE_EVENTS", "false").strip().lower()
    result = {"mode": mode, "reuse": [], "same": [], "events": {}, "live": "", "note": ""}
    try:
        if mode not in ("true", "shadow"):
            result["note"] = "switched off"
            return
        events = compute()
        result["events"] = events
        forced = ""
        if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
            forced = "the nightly build rebuilds everything and checks the reuse"
        elif os.environ.get("CLEAR_CACHE", "").lower() == "true":
            forced = "rebuild from scratch was ticked"
        elif "[full]" in os.environ.get("COMMIT_MESSAGE", ""):
            forced = "[full] in the commit message"
        elif git("status", "--porcelain", "--untracked-files=no").strip():
            forced = "tracked files were modified before the build"
        live, live_trees = {}, {}
        try:
            commit = pages_git("rev-parse", "FETCH_HEAD").strip()
            result["live"] = commit
            env = dict(os.environ, GIT_DIR=os.environ["PAGES_GIT_DIR"])
            live_trees = {n: v[1] for n, v in ls_tree(commit, env).items() if v[0] == "tree"}
            raw = pages_git("show", commit + ":fingerprints.json", check=False)
            live = (json.loads(raw) if raw.strip() else {}).get("events", {})
        except Exception as e:   # no gh-pages yet, or no fingerprints on it: everything is built
            result["note"] = "no fingerprints on the live site (%s)" % type(e).__name__
        same = [e for e in events if e in live_trees and live.get(e, {}).get("fp") == events[e]["fp"]]
        result["same"] = same
        result["live_trees"] = {e: live_trees[e] for e in same}
        if mode == "true" and not forced:
            result["reuse"] = same
        rebuilt = [e for e in events if e not in same]
        head = "### Finished events: %d of %d unchanged" % (len(same), len(events))
        if result["reuse"]:
            head += " and kept as they are on the live site"
        elif forced:
            head += "; all rebuilt anyway (%s)" % forced
        elif mode == "shadow":
            head += "; all rebuilt anyway (reuse is in its trial week: this run only checks it)"
        lines = [head]
        for e in rebuilt[:12]:
            lines.append("- rebuilt `%s`: %s" % (e, why(events[e], live.get(e))))
        if len(rebuilt) > 12:
            lines.append("- ... and %d more" % (len(rebuilt) - 12))
        summary("\n".join(lines))
    except Exception as e:
        result.update(reuse=[], note="WARN %s: %s" % (type(e).__name__, e))
        print("WARN fingerprint plan: %s: %s - nothing is reused" % (type(e).__name__, e))
    finally:
        with open(PLAN, "w", encoding="utf-8") as f:
            json.dump(result, f, sort_keys=True)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write("reuse=%s\n" % " ".join(result["reuse"]))
        # the pages each reused event has, for the home page's /404-index.json (it lists them from the built folders)
        pages = {}
        try:
            env = dict(os.environ, GIT_DIR=os.environ.get("PAGES_GIT_DIR", ""))
            for e in result["reuse"]:
                pages[e] = sorted(n for n in ls_tree(result["live_trees"][e], env) if n.lower().endswith(".html") and n.lower() != "index.html")
        except Exception as e:
            print("WARN fingerprint plan: page lists of reused events not read (%s)" % e)
        with open(os.path.join(STATE, "pages.json"), "w", encoding="utf-8") as f:
            json.dump(pages, f, sort_keys=True, ensure_ascii=False)


def load_plan():
    with open(PLAN, encoding="utf-8") as f:
        return json.load(f)


def finish():
    """static/fingerprints.json: what each finished event folder of this build was made from."""
    try:
        p = load_plan()
        if not p.get("events"):
            return
        missing = {}
        try:
            with open(os.path.join(STATE, "teasers-missing.json"), encoding="utf-8") as f:
                missing = json.load(f)
        except (OSError, ValueError):
            missing = None   # the pictures step did not report: no folder of this build is recorded as complete
        try:   # PNGs the deploy had no time to make smaller (optimize_images.py --squeeze): that folder is not done yet
            with open(os.path.join(STATE, "squeeze-pending.json"), encoding="utf-8") as f:
                squeezing = json.load(f)
        except (OSError, ValueError):
            squeezing = None   # the squeeze did not report: likewise, nothing is recorded
        live = {}
        if p["reuse"]:
            raw = pages_git("show", p["live"] + ":fingerprints.json", check=False)
            live = (json.loads(raw) if raw.strip() else {}).get("events", {})
        out = {}
        for e, rec in p["events"].items():
            if e in p["reuse"]:
                out[e] = live.get(e, rec)
            elif (missing is not None and not missing.get(e) and squeezing is not None and not squeezing.get(e)
                  and os.path.isfile(os.path.join("static", e, "index.html"))):
                out[e] = rec    # a folder still waiting for pictures is not recorded: the next build completes it
        with open(os.path.join("static", "fingerprints.json"), "w", encoding="utf-8") as f:
            json.dump({"v": V, "events": out}, f, sort_keys=True)
        print("fingerprint: %d finished event(s) recorded, %d reused" % (len(out), len(p["reuse"])))
    except Exception as e:
        print("WARN fingerprint finish: %s: %s" % (type(e).__name__, e))


def graft():
    """Reused event folders (and the link-preview pictures their pages point at) into the index being deployed."""
    if not os.path.exists(PLAN):
        return
    p = load_plan()
    if not p["reuse"]:
        return
    for e in p["reuse"]:
        if git("ls-files", "--", e + "/").strip():
            raise RuntimeError("%s was both built and marked for reuse" % e)
        # entry by entry from the folder's listing: "read-tree --prefix" would download every file of the folder
        entries = []
        for l in git("ls-tree", "-r", "-z", p["live_trees"][e]).split("\0"):
            if l:
                meta, path = l.split("\t", 1)
                entries.append("%s\t%s/%s" % (meta, e, path))
        git("update-index", "--add", "-z", "--index-info", inp=("\0".join(entries) + "\0").encode("utf-8", "surrogateescape"))
    # /og/<hash>.jpg and /anim/<hash>.webp (animated GIFs, 2026-12-11) are shared by all pages: keep the live ones,
    # a reused page still points at them
    have = set(git("ls-files", "-z", "--", "og/", "anim/").split("\0"))
    add = [l for l in git("ls-tree", "-r", "-z", p["live"], "--", "og/", "anim/").split("\0")
           if l and l.split("\t", 1)[1] not in have]
    if add:
        git("update-index", "--add", "-z", "--index-info", inp=("\0".join(add) + "\0").encode("utf-8", "surrogateescape"))
    print("fingerprint: %d event folder(s) kept from the live site, %d link-preview picture(s) carried over" % (len(p["reuse"]), len(add)))


def referee(old, new_tree):
    """A full build: every event whose fingerprint equals the live one must have come out identical to the live folder."""
    try:
        p = load_plan()
        check = [e for e in p.get("same", []) if e not in p["reuse"]]
        if not check or not old:
            return
        bad = []
        for e in check:
            now = git("rev-parse", "-q", "--verify", "%s:%s" % (new_tree, e), check=False).strip()
            if now == p["live_trees"][e]:
                continue
            names = [n for n in git("diff-tree", "-r", "--name-only", p["live_trees"][e], now, check=False).splitlines()
                     if os.path.basename(n) not in VOLATILE]
            if names:
                bad.append((e, names))
        if not bad:
            summary("### Reuse check: all %d unchanged finished events came out identical to the live site" % len(check))
            return
        lines = ["### Reuse check: %d of %d unchanged finished events came out DIFFERENT (the fresh build is deployed)" % (len(bad), len(check))]
        for e, names in bad[:15]:
            lines.append("- `%s`: %d file(s), e.g. %s" % (e, len(names), ", ".join("`%s`" % n for n in names[:4])))
        summary("\n".join(lines))
        print("::warning::Reuse check: %d finished event(s) differ from the live site although their fingerprint is the same" % len(bad))
    except Exception as e:
        print("WARN fingerprint referee: %s: %s" % (type(e).__name__, e))


STAMP_FILES = ("build.json", "fingerprints.json")   # always differ: the build's time, the calendar
STAMP_RE = re.compile(rb'<meta name="build" content="[0-9a-f]+">'                 # a page's own stamp (rewrite_assets.py)
                      rb'|\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2}| UTC)?')   # times


def unchanged(old, new_tree):
    """Exit 0 when the new tree differs from the live commit only in build stamps: build.json, fingerprints.json, and
    sitemaps and /status/ files (their lastmod / "built" times) that are equal once times and page stamps are masked -
    the /status/ numbers themselves still count. Anything else, or any doubt, is a change (exit 1) and gets deployed."""
    try:
        if not old:
            return 1
        names = [n for n in git("diff-tree", "-r", "--name-only", "-z", old + "^{tree}", new_tree).split("\0") if n]
        for n in names:
            if n in STAMP_FILES:
                continue
            # only files that carry the build's time; elsewhere a time may be content (a talk moved to 10:00)
            if not (n == "sitemap.xml" or n.endswith("/sitemap.xml") or n.startswith("status/")):
                return 1
            a = subprocess.run(["git", "cat-file", "blob", "%s:%s" % (old, n)], capture_output=True)
            b = subprocess.run(["git", "cat-file", "blob", "%s:%s" % (new_tree, n)], capture_output=True)
            if a.returncode or b.returncode or STAMP_RE.sub(b"", a.stdout) != STAMP_RE.sub(b"", b.stdout):
                return 1
        return 0
    except Exception as e:
        print("WARN fingerprint unchanged: %s: %s - deploying" % (type(e).__name__, e))
        return 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "plan":
        plan()
    elif cmd == "finish":
        finish()
    elif cmd == "graft":
        graft()      # errors stop the deploy step: a half-assembled site must never go out
    elif cmd == "referee":
        referee(sys.argv[2], sys.argv[3])
    elif cmd == "unchanged":
        sys.exit(unchanged(sys.argv[2], sys.argv[3]))
    else:
        sys.exit(__doc__)
