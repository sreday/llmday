#!/usr/bin/env python3
"""Optimize images in static/ directory for web deployment.

Content-addressed cache (2026-09-30): an image whose bytes and settings were
optimized before is not re-encoded. The optimized bytes are kept in
.cache/images/<sha256 of this script, the settings, the Pillow version and the
source bytes>, so
a replaced image (even under the same name) always misses, and the 35 copies
of each sponsor logo cost one encode. CI keeps .cache/ between runs with
actions/cache; --prune drops entries unused for 14 days.

--squeeze (2026-12-11, GitHub Pages publishes reliably only under 1 GB): a second pass, run after the teaser PNGs
and the link previews are in place (so neither's cache keys move). It makes PNGs smaller at the same URL:
  - generated artwork - talk teaser cards, City view cards, sponsor / host cards, YouTube thumbnails (the data-file names
    of a teasers page's tz-card / cv-card / sp-card / th-card): palette reduction (libimagequant, the pngquant engine, quality floor 85), then a
    lossless pass; a result larger than the input is never kept (Marek approved this quality on two samples)
  - headshots, ambassadors, painted backgrounds, event cards, ambassadorship art, profile and venue pictures: lossless only (oxipng; pixels unchanged, text metadata stripped, colour profiles kept)
  - never touched: logos of any kind (sponsors/, hosts, brand logos, stickers, icons, media / brand kit), anything not
    listed above, and the frozen SREday 2022-2024 archives
Cached like the rest (its own SQUEEZE_VERSION in the key). --budget SECONDS: the deploy stops starting new work after
that long and leaves the rest as it is (still valid PNGs); it reports pending=N and the render job after the deploy
squeezes everything, saves the cache and queues one more deploy.
"""

import hashlib
import os
import sys
from pathlib import Path
import PIL
from PIL import Image

STATIC_DIR = Path("static")

MAX_PROFILE_SIZE = (400, 400)   # speakers, ambassadors
MAX_LOGO_WIDTH = 400            # sponsor logos
MAX_PHOTO_WIDTH = 1200          # event photos, venue
MAX_CARD_WIDTH = 800            # event card images
MAX_STICKER = (600, 600)        # brand stickers/logos (shown at <= 300 px)
MAX_IMAGE_WIDTH = 1200          # other site images (mascots, ambassadorship art, host logos)
MAX_HERO_WIDTH = 1600           # hero/slideshow photos and painted backgrounds (darkened, full-width)
JPEG_QUALITY = 85
WEBP_QUALITY = 78               # lossy WebP siblings of photos; PNG graphics get lossless WebP; kept only when >= 10% smaller
WEBP_QUALITY_HERO = 72          # photos/: big backgrounds under a dark overlay
WEBP_SKIP = ("favicon", "apple-touch", "android-chrome", "/teasers/")
MIN_FILE_SIZE = 10 * 1024       # skip files under 10KB
# SREday 2022-2024 archives are frozen: the steps added for page weight (resizes, WebP, posters)
# leave their static/ output alone (rewrite_assets.py skips them too)
FROZEN_EVENTS = ("2022-", "2023-", "2024-")


def frozen(path):
    return path.relative_to(STATIC_DIR).parts[0].startswith(FROZEN_EVENTS)

CACHE_DIR = Path(os.environ.get("SITE_CACHE_DIR", ".cache")) / "images"
# The version of this script in every key. It was this file's own hash, so any edit (a comment, a new step) made every
# image miss and the next deploy re-encode thousands of them. Since 2026-12-11 it is fixed at the hash the file had
# then (the keys stay as they were): bump it by hand when a change alters how an existing step's output comes out.
SCRIPT_HASH = "9d956d8e10b42dd1"
# Animated GIFs (2026-12-11): an animated WebP of each distinct GIF, at static/anim/<sha1 of the GIF>.webp - one file
# for all the copies of a GIF (LLMday's 9.9 MB footer llama sat in every event folder). rewrite_assets.py points the
# pages at it and deletes the ones no page uses; the GIFs stay where they were, at the same URLs.
ANIM_DIR = "anim"
_used = set()
_stats = {"hit": 0, "miss": 0}


def cached(settings, optimize):
    """Wrap an in-place optimizer so identical input + settings reuse the stored result."""
    def run(path):
        if path.stat().st_size < MIN_FILE_SIZE:
            return
        data = path.read_bytes()
        key = hashlib.sha256(("%s|%s|%s|" % (SCRIPT_HASH, settings, PIL.__version__)).encode() + data).hexdigest()
        entry = CACHE_DIR / key
        _used.add(key)
        if entry.exists():
            path.write_bytes(entry.read_bytes())
            os.utime(entry)  # last used now: --prune keeps it
            _stats["hit"] += 1
            return
        optimize(path)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(".tmp")
        tmp.write_bytes(path.read_bytes())
        tmp.replace(entry)
        _stats["miss"] += 1
    return run


PRUNE_DAYS = 14  # --prune removes entries not used for this long


def prune_cache():
    """Delete cache entries unused for PRUNE_DAYS (not merely unused by this run, so a Pillow upgrade
    rolling out unevenly across runners doesn't wipe the other version's entries every run)."""
    if not CACHE_DIR.exists():
        return
    import time
    cutoff = time.time() - PRUNE_DAYS * 86400
    removed = 0
    for entry in CACHE_DIR.iterdir():
        if entry.name not in _used and entry.stat().st_mtime < cutoff:
            entry.unlink()
            removed += 1
    print(f"Image cache: pruned {removed} entries unused for {PRUNE_DAYS} days")


def optimize_png(path, max_size, keep_alpha=True):
    """Resize and optimize a PNG file in-place."""
    if path.stat().st_size < MIN_FILE_SIZE:
        return
    try:
        img = Image.open(path)
        original_size = path.stat().st_size
        img.thumbnail(max_size, Image.LANCZOS)
        img.save(path, "PNG", optimize=True)
        new_size = path.stat().st_size
        print(f"  {path}: {original_size // 1024}KB -> {new_size // 1024}KB")
    except Exception as e:
        print(f"  WARNING: {path}: {e}")


def optimize_jpeg(path, max_width):
    """Resize and optimize a JPEG file in-place."""
    if path.stat().st_size < MIN_FILE_SIZE:
        return
    try:
        img = Image.open(path)
        original_size = path.stat().st_size
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        if img.mode == "RGBA":
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[3])
            img = bg
        img.save(path, "JPEG", quality=JPEG_QUALITY, optimize=True)
        new_size = path.stat().st_size
        print(f"  {path}: {original_size // 1024}KB -> {new_size // 1024}KB")
    except Exception as e:
        print(f"  WARNING: {path}: {e}")


def make_webp(path):
    """Write <name>.webp next to an optimized PNG/JPEG (cached like the in-place steps).

    _build/rewrite_assets.py then points src/srcset/url() references at the .webp; the
    original stays for og:image tags and old links. No .webp when it isn't >= 10% smaller.
    """
    if path.stat().st_size < MIN_FILE_SIZE or any(s in str(path) for s in WEBP_SKIP):
        return
    data = path.read_bytes()
    quality = WEBP_QUALITY_HERO if "photos" in path.parts else WEBP_QUALITY
    # PNGs are graphics (sponsor logos, stickers, slides, text): lossless WebP, same pixels, so sponsors never
    # see a blurred or fringed logo (Marek 2026-10-03). Only photos (JPEGs, photos/ backgrounds) go lossy.
    lossless = path.suffix.lower() == ".png" and "photos" not in path.parts
    key = hashlib.sha256(("%s|webp|%s|%s|%s|" % (SCRIPT_HASH, quality, lossless, PIL.__version__)).encode() + data).hexdigest()
    entry = CACHE_DIR / key
    _used.add(key)
    out = path.with_suffix(".webp")
    if entry.exists():
        os.utime(entry)
        _stats["hit"] += 1
    else:
        try:
            img = Image.open(path)
            img.load()
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "transparency" in img.info or img.mode in ("LA", "PA") else "RGB")
            import io
            buf = io.BytesIO()
            if lossless:
                img.save(buf, "WEBP", lossless=True, quality=80, method=4, exact=True)
            else:
                img.save(buf, "WEBP", quality=quality, method=4)
            webp = buf.getvalue()
        except Exception as e:
            print(f"  WARNING: {path}: {e}")
            return
        # an empty entry records "WebP not worth it" so it isn't retried every run
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(".tmp")
        tmp.write_bytes(webp if len(webp) <= 0.9 * len(data) else b"")
        tmp.replace(entry)
        _stats["miss"] += 1
    webp = entry.read_bytes()
    if webp:
        out.write_bytes(webp)
    elif out.exists():
        out.unlink()


def make_poster(gif):
    """<name>.poster.webp (first frame, alpha kept) for a GIF that has a .mp4 or .webm sibling:
    rewrite_assets.py turns such GIFs into lazy <video> loops and shows this until the video plays."""
    if not (gif.with_suffix(".mp4").exists() or gif.with_suffix(".webm").exists()):
        return
    data = gif.read_bytes()
    key = hashlib.sha256(("%s|poster|%s|" % (SCRIPT_HASH, PIL.__version__)).encode() + data).hexdigest()
    entry = CACHE_DIR / key
    _used.add(key)
    if entry.exists():
        os.utime(entry)
        _stats["hit"] += 1
    else:
        import io
        img = Image.open(gif)
        img.seek(0)
        frame = img.convert("RGBA")
        frame.thumbnail((480, 480), Image.LANCZOS)
        buf = io.BytesIO()
        frame.save(buf, "WEBP", quality=WEBP_QUALITY, method=4)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(".tmp")
        tmp.write_bytes(buf.getvalue())
        tmp.replace(entry)
        _stats["miss"] += 1
    gif.with_name(gif.stem + ".poster.webp").write_bytes(entry.read_bytes())


def anim_name(data):
    """static/anim/<name> of a GIF's animated WebP (rewrite_assets.py computes the same name)."""
    return hashlib.sha1(data).hexdigest()[:12] + ".webp"


def make_anim_webp(gif):
    """An animated WebP of the GIF (every frame, its timing, loop and transparency kept; lossy like the photos' WebP),
    written once per distinct GIF to static/anim/. No file when it is not >= 10% smaller than the GIF."""
    data = gif.read_bytes()
    if len(data) < MIN_FILE_SIZE:
        return
    out = STATIC_DIR / ANIM_DIR / anim_name(data)
    if out.exists():   # another copy of the same GIF
        return
    key = hashlib.sha256(("%s|anim|%s|%s|" % (SCRIPT_HASH, WEBP_QUALITY, PIL.__version__)).encode() + data).hexdigest()
    entry = CACHE_DIR / key
    _used.add(key)
    if entry.exists():
        os.utime(entry)
        _stats["hit"] += 1
    else:
        try:
            import io
            from PIL import ImageSequence
            img = Image.open(gif)
            frames, durations = [], []
            for frame in ImageSequence.Iterator(img):
                frames.append(frame.convert("RGBA"))
                durations.append(frame.info.get("duration") or img.info.get("duration") or 100)
            buf = io.BytesIO()
            frames[0].save(buf, "WEBP", save_all=True, append_images=frames[1:], duration=durations,
                           loop=img.info.get("loop", 0), quality=WEBP_QUALITY, method=4)
            webp = buf.getvalue()
            del frames
        except Exception as e:
            print(f"  WARNING: {gif}: {e}")
            return
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(".tmp")
        tmp.write_bytes(webp if len(webp) <= 0.9 * len(data) else b"")
        tmp.replace(entry)
        _stats["miss"] += 1
        print(f"  {gif}: animated WebP {len(data) // 1024}KB -> {len(webp) // 1024}KB")
    webp = entry.read_bytes()
    if webp:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(webp)


SQUEEZE_VERSION = "squeeze-v1"   # bump to redo every squeezed PNG once
SQUEEZE_QUALITY = (85, 100)      # libimagequant min / max quality (pngquant --quality=85-100)
SQUEEZE_LOSSY_KINDS = (r'class="tz-card" id="tz-card-\d+" data-file="([^"]+)"',          # talk teaser cards
                       r'class="th-card[^"]*" id="th-card-\d+" data-file="([^"]+)"',     # YouTube thumbnails
                       r'class="tz-card cv-card" id="cv-card-\d+" data-file="([^"]+)"',  # City view cards
                       r'class="tz-card sp-card[^"]*" id="sp-card-[a-z]+-\d+" data-file="([^"]+)"')  # sponsor / host cards
SQUEEZE_LOSSLESS_KINDS = ()
SQUEEZE_LOSSLESS = ("speakers/*.png", "ambassadors/*.png", "photos/*.png", "assets/images/events/*.png",
                    "assets/images/ambassadorship/*.png", "assets/images/profiles/*.png", "20*/assets/images/venue/*.png")


def squeeze_bytes(job):
    """(png bytes, lossy) -> the smallest of: the input, its lossless re-encode, and (lossy) its palette version."""
    data, lossy = job
    import io
    import oxipng
    best = data
    if lossy:
        try:
            import imagequant
            img = Image.open(io.BytesIO(data))
            img.load()
            q = imagequant.quantize_pil_image(img, dithering_level=1.0, max_colors=256,
                                              min_quality=SQUEEZE_QUALITY[0], max_quality=SQUEEZE_QUALITY[1])
            buf = io.BytesIO()
            q.save(buf, "PNG")
            out = oxipng.optimize_from_memory(buf.getvalue(), level=2, strip=oxipng.StripChunks.safe())
            if len(out) < len(best):
                best = out
        except RuntimeError:   # libimagequant: the quality floor cannot be met - lossless only
            pass
        except Exception as e:
            print(f"  WARNING squeeze (palette): {e}")
        if best is not data:   # the palette version is always far below a lossless one: skip the slow full-colour pass
            return best
    try:
        out = oxipng.optimize_from_memory(data, level=2, strip=oxipng.StripChunks.safe())
        if len(out) < len(best):
            best = out
    except Exception as e:
        print(f"  WARNING squeeze (lossless): {e}")
    return best


def squeeze_targets():
    """[(path, lossy)] for the --squeeze pass."""
    import re
    out = {}
    for pattern in SQUEEZE_LOSSLESS:
        for f in STATIC_DIR.glob(pattern):
            if not frozen(f):
                out[f] = False
    for page in STATIC_DIR.glob("20*/teasers/index.html"):
        if frozen(page):
            continue
        html = page.read_text(encoding="utf-8", errors="replace")
        for kinds, lossy in ((SQUEEZE_LOSSLESS_KINDS, False), (SQUEEZE_LOSSY_KINDS, True)):
            for card_re in kinds:
                for name in re.findall(card_re, html):
                    f = page.parent / name
                    if f.is_file() and f.suffix.lower() == ".png":
                        out[f] = lossy
    return sorted(out.items())


_pending_paths = []   # PNGs the budget left as they are: their event folders are not recorded as finished (fingerprint.py)
_squeeze_ok = False   # the squeeze ran to its end (it may still have left PNGs for the render job)


def squeeze(budget=None, jobs=4):
    import time
    from concurrent.futures import ProcessPoolExecutor
    try:
        import imagequant, oxipng   # noqa: F401
        versions = "%s|%s" % (getattr(imagequant, "__version__", "?"), getattr(oxipng, "__version__", "?"))
    except ImportError as e:
        print(f"WARN squeeze: {e} - nothing squeezed")
        return 0, 0
    t0 = time.time()
    targets = squeeze_targets()
    before = after = 0
    todo = {}   # cache key -> (data, lossy, [paths])
    hit = 0
    for f, lossy in targets:
        data = f.read_bytes()
        before += len(data)
        key = hashlib.sha256(("%s|%s|%s|%s|%s|" % (SQUEEZE_VERSION, lossy, SQUEEZE_QUALITY, versions, PIL.__version__)).encode() + data).hexdigest()
        entry = CACHE_DIR / key
        _used.add(key)
        if entry.exists():
            os.utime(entry)
            out = entry.read_bytes() or data   # an empty entry: no smaller version
            if out != data:
                f.write_bytes(out)
            after += len(out)
            hit += 1
        else:
            todo.setdefault(key, (data, lossy, []))[2].append(f)
    done = pending = 0
    keys = list(todo)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=max(1, jobs)) as pool:
        for i in range(0, len(keys), jobs * 2):
            if budget is not None and time.time() - t0 > budget:
                rest = keys[i:]
                pending = sum(len(todo[k][2]) for k in rest)
                _pending_paths.extend(f for k in rest for f in todo[k][2])
                after += sum(len(todo[k][0]) * len(todo[k][2]) for k in rest)
                break
            batch = keys[i:i + jobs * 2]
            for key, out in zip(batch, pool.map(squeeze_bytes, [(todo[k][0], todo[k][1]) for k in batch])):
                data, _, paths = todo[key]
                tmp = (CACHE_DIR / key).with_suffix(".tmp")
                tmp.write_bytes(b"" if out == data else out)
                tmp.replace(CACHE_DIR / key)
                for f in paths:
                    if out != data:
                        f.write_bytes(out)
                    after += len(out)
                done += 1
    print(f"Squeeze: {len(targets)} PNGs, {hit} from cache, {done} squeezed now, {pending} left for the render job; "
          f"{before // 1024 // 1024} MB -> {after // 1024 // 1024} MB in {time.time() - t0:.0f} s")
    global _squeeze_ok
    _squeeze_ok = True
    return done, pending


def process_files(pattern, handler, label, skip_frozen=False):
    """Find files matching glob pattern under STATIC_DIR and process them."""
    files = sorted(f for f in STATIC_DIR.glob(pattern) if not (skip_frozen and frozen(f)))
    if not files:
        return 0, 0
    print(f"\n{label} ({len(files)} files)...")
    before = sum(f.stat().st_size for f in files)
    for f in files:
        handler(f)
    after = sum(f.stat().st_size for f in files)
    return before, after


def main():
    if not STATIC_DIR.exists():
        print("No static/ directory found, skipping optimization")
        return

    total_before = 0
    total_after = 0

    groups = [
        ("speakers/*.png",                   cached("png|400x400", lambda f: optimize_png(f, MAX_PROFILE_SIZE)), "Speaker photos"),
        ("ambassadors/*.png",                cached("png|400x400", lambda f: optimize_png(f, MAX_PROFILE_SIZE)), "Ambassador photos"),
        ("sponsors/*.png",                   cached("png|400x9999", lambda f: optimize_png(f, (MAX_LOGO_WIDTH, 9999))), "Sponsor logos"),
        ("20*/sponsors/*.png",               cached("png|400x9999", lambda f: optimize_png(f, (MAX_LOGO_WIDTH, 9999))), "Per-event sponsor logos"),
        ("assets/images/events/*.png",       cached("png|800x9999", lambda f: optimize_png(f, (MAX_CARD_WIDTH, 9999))), "Event card images (png)"),
        ("assets/images/events/*.jpg",       cached("jpeg|800|q85", lambda f: optimize_jpeg(f, MAX_CARD_WIDTH)), "Event card images (jpg)"),
        ("assets/images/events/*.jpeg",      cached("jpeg|800|q85", lambda f: optimize_jpeg(f, MAX_CARD_WIDTH)), "Event card images (jpeg)"),
        ("20*/assets/images/venue/*.jpg",    cached("jpeg|1200|q85", lambda f: optimize_jpeg(f, MAX_PHOTO_WIDTH)), "Venue photos (jpg)"),
        ("20*/assets/images/venue/*.jpeg",   cached("jpeg|1200|q85", lambda f: optimize_jpeg(f, MAX_PHOTO_WIDTH)), "Venue photos (jpeg)"),
        # Brand stickers and logos were served at full size (sreday_sticker.png 2000x2000, 3-5 MB)
        ("assets/images/*sticker*.png",      cached("png|600x600", lambda f: optimize_png(f, MAX_STICKER)), "Stickers"),
        ("assets/images/*logo*.png",         cached("png|600x600", lambda f: optimize_png(f, MAX_STICKER)), "Logos"),
        ("20*/assets/images/*sticker*.png",  cached("png|600x600", lambda f: optimize_png(f, MAX_STICKER)), "Per-event stickers"),
        ("20*/assets/images/*logo*.png",     cached("png|600x600", lambda f: optimize_png(f, MAX_STICKER)), "Per-event logos"),
        ("assets/images/profiles/*.png",     cached("png|400x400", lambda f: optimize_png(f, MAX_PROFILE_SIZE)), "Profile photos"),
        ("assets/images/*/*.png",            cached("png|1200x9999", lambda f: optimize_png(f, (MAX_IMAGE_WIDTH, 9999))), "Site images (png)"),
        ("assets/images/*.png",              cached("png|1200x9999", lambda f: optimize_png(f, (MAX_IMAGE_WIDTH, 9999))), "Other site images (png)"),
        ("photos/*.png",                     cached("png|1600x9999", lambda f: optimize_png(f, (MAX_HERO_WIDTH, 9999))), "Painted backgrounds (png)"),
        ("photos/*.jpg",                     cached("jpeg|1600|q85", lambda f: optimize_jpeg(f, MAX_HERO_WIDTH)), "Hero photos resized (jpg)"),
        ("photos/*.jpeg",                    cached("jpeg|1600|q85", lambda f: optimize_jpeg(f, MAX_HERO_WIDTH)), "Hero photos resized (jpeg)"),
        ("assets/images/*.jpg",              cached("jpeg|1600|q85", lambda f: optimize_jpeg(f, MAX_HERO_WIDTH)), "Site images (jpg)"),
        ("20*/assets/images/*.jpg",          cached("jpeg|1600|q85", lambda f: optimize_jpeg(f, MAX_HERO_WIDTH)), "Per-event images (jpg)"),
    ]

    for pattern, handler, label in groups:
        # per-event sponsor logos and venue photos were optimized before the archives froze; the newer steps skip them
        legacy = pattern.startswith("20*/sponsors/") or "/venue/" in pattern
        before, after = process_files(pattern, handler, label, skip_frozen=not legacy)
        total_before += before
        total_after += after

    webp_sources = [f for ext in ("png", "jpg", "jpeg") for f in STATIC_DIR.rglob(f"*.{ext}") if not frozen(f)]
    print(f"\nWebP siblings ({len(webp_sources)} candidates)...")
    for f in webp_sources:
        make_webp(f)

    gifs = sorted(g for g in STATIC_DIR.rglob("*.gif") if not frozen(g))
    for gif in gifs:
        make_poster(gif)
    print(f"\nAnimated WebP of GIFs ({len(gifs)} files)...")
    for gif in gifs:
        make_anim_webp(gif)

    print(f"\nImage cache: {_stats['hit']} reused, {_stats['miss']} optimized")
    if "--prune" in sys.argv:
        prune_cache()

    if total_before > 0:
        saved = total_before - total_after
        print(f"\n{'=' * 60}")
        print(f"Total: {total_before // 1024 // 1024}MB -> {total_after // 1024 // 1024}MB "
              f"(saved {saved // 1024 // 1024}MB, {saved * 100 // total_before}%)")
    else:
        print("\nNo images found to optimize.")


if __name__ == "__main__":
    if "--squeeze" in sys.argv:
        budget = float(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else None
        try:
            done, pending = squeeze(budget)
        except Exception as e:   # never break the deploy over a smaller file
            print(f"WARN squeeze: {type(e).__name__}: {e}")
            done, pending = 0, 0
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"squeezed={done}\npending={pending}\n")
        # per event folder, for fingerprint.py finish: a folder still waiting for smaller PNGs is not recorded, so the
        # next build makes it again instead of keeping the bigger PNGs (2026-12-13). No file (the squeeze failed) = none recorded.
        fp_dir = os.path.join(".build", ".fp")
        if os.path.isdir(fp_dir) and _squeeze_ok:
            try:
                import json
                by_event = {}
                for p_ in _pending_paths:
                    parts = Path(p_).relative_to(STATIC_DIR).parts
                    key = parts[0] if len(parts) > 1 else ""
                    by_event[key] = by_event.get(key, 0) + 1
                with open(os.path.join(fp_dir, "squeeze-pending.json"), "w", encoding="utf-8") as f:
                    json.dump(by_event, f, sort_keys=True)
            except Exception as e:
                print(f"WARN squeeze: pending list not written ({type(e).__name__}: {e})")
    else:
        main()
