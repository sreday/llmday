"""The events' thumbnails "on stage" (Marek 2026-12-23): the link preview of all the event's pages (WhatsApp, Slack, LinkedIn ...) and a download on /<event>/teasers/ (Media kit). The home page
shows its own cards (photo_url, the engraved skylines): "For the main website, we'll roll back the old visuals for now, I like them more."

    python _assets/stage-cards/make_cards.py [event ...]      from the root of the repo; no event = every one in home/stage_cards.json
    python _assets/stage-cards/make_cards.py --missing        only the events from 2027 on that have none, or whose day, city or FREE moved. The Makefile runs this before every build, so a new conference
                                                              always has its thumbnail ("made every time we launch a new conference"); nothing missing = nothing done, nothing installed

A new event needs nothing but its folder: the day, the city and FREE (registration_free) come from its metadata.yml, the four things from its city (home/assets/stage/city/<stage_city>/, pictures 0 to 5).
A city without pieces gets our own (OURS below) until it has some; then the thumbnail is made anew by itself. To choose the words or the things, edit the event's line in home/stage_cards.json (things: big
left, small left, big right, small right), run this with the event's name and LOOK AT THE PICTURE. Pick things that stand out from the light behind them: a red bus on the blue side. Commit the picture
and the line; what the deploy made by itself is kept in its cache only.

What it does for each event: finds the biggest size at which every thing stays clear of the words, the logo, the badge, the edge and the others, also while it floats and follows the mouse, writes
the places down ("at": middle x and y, size, in 800ths of the card's width) and photographs home/_templates/_stage_card.html with assets/stage/stage.css:
    home/assets/stage/cards/<brand>-<event>.jpg       1200 x 600
and a square of its own beside it (Marek 2026-12-28: "Instead of trimming like this, make dedicated square thumbnails"), for chats that show a square, such as WhatsApp:
    home/assets/stage/cards/<brand>-<event>-square.jpg   1200 x 1200   (square_html below; _build/og_images.py offers it as the page's second picture)
Needs Chrome and: pip install playwright pillow numpy jinja2 pyyaml (the deploy installs what it lacks). The same file in the SREday, LLMday and PLATFORMday repos.
"""
import base64, glob, hashlib, io, json, os, re, shutil, subprocess, sys
from urllib.parse import unquote, urlsplit
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOME = os.path.join(ROOT, "home")
STAGE = os.path.join(HOME, "assets", "stage")
DATA = os.path.join(HOME, "stage_cards.json")
CACHE = os.path.join(ROOT, os.environ.get("SITE_CACHE_DIR", ".cache"), "stage-cards")
FIRST_YEAR = 2027                            # --missing looks from here on; the older events got theirs by hand (December 24 2026): name them to make one again
THINGS = [0, 1, 3, 4]                        # of a city's six, when nobody has chosen yet
OURS = ["terminal", "left", "chart", "right"]   # the home page header's own pieces (home/assets/stage/home/), for a city that has none
with open(os.path.join(HOME, "metadata.yml"), encoding="utf-8") as _f:
    BRAND = yaml.safe_load(_f)["brand_name"]
SITE = "http://card.test/"
DEPTH = (1.1, 1.4, 1.2, 1.3)                 # --d of the four things in stage.css
SWAY_X, SWAY_Y, FLOAT = 7, 4.5, 5            # how far a thing goes with the mouse (times its depth) and floats, in 800ths
AIR = 4                                      # what stays free at the very least,
AIR_WORDS = 11                               # and beside the words
SIDE = 24                                    # the outermost strip stays empty (Marek 2026-12-28: "allow a small margin, it looks super packed"); LinkedIn also shows link pictures a little narrower than 2:1
# where each thing would like to be (middle), the largest room it may take (width, height) and the largest area it may cover
WISH = [((-262, 128), (190, 176), 25000), ((-282, 304), (142, 122), 10800), ((262, 130), (190, 176), 25000), ((282, 304), (142, 122), 10800)]
TYPES = {".css": "text/css", ".webp": "image/webp", ".woff2": "font/woff2", ".html": "text/html; charset=utf-8"}


def serve(route):
    path = [p for p in unquote(urlsplit(route.request.url).path).split("/") if p]
    if path[:1] == ["theme"]:
        f = os.path.join(ROOT, "_assets", "template_v1", "assets", *path[1:])
    else:
        f = os.path.join(HOME, *path)
    if os.path.isfile(f):
        with open(f, "rb") as fh:
            route.fulfill(status=200, body=fh.read(), headers={"content-type": TYPES.get(os.path.splitext(f)[1], "application/octet-stream"), "access-control-allow-origin": "*"})
    else:
        print("MISSING", f)
        route.fulfill(status=404, body="")


def page_html(card):
    with open(os.path.join(HOME, "_templates", "_stage_card.html"), encoding="utf-8") as f:
        inner = jinja2.Template(f.read()).render(stage_card=card, brand_name=BRAND)
    return ('<!doctype html><meta charset="utf-8"><base href="%s"><link rel="stylesheet" href="theme/css/fonts.css"><link rel="stylesheet" href="assets/stage/stage.css">'
            '<style>body{margin:0;background:#fff}#o{width:800px}</style><div id="o">%s</div>') % (SITE, inner)


def show(pg, card):
    pg.unroute_all()
    pg.route(SITE + "**/*", serve)
    pg.route(SITE + "card", lambda r: r.fulfill(status=200, body=page_html(card), headers={"content-type": "text/html; charset=utf-8"}))
    pg.goto(SITE + "card", wait_until="load")
    pg.evaluate("Promise.all([document.fonts.load('800 20px Montserrat'),document.fonts.load('600 20px Montserrat'),...[...document.images].map(i=>i.decode())])")


def mask(im, size):
    """what is painted of a picture shown at that size, one point per 800th"""
    n = max(2, round(size))
    return np.asarray(im.getchannel("A").resize((n, n), Image.BOX)) > 40


def grown(m, dx, dy):
    """the same points, each made (2 dx + 1) wide and (2 dy + 1) high"""
    dx, dy, m = int(np.ceil(dx)), int(np.ceil(dy)), m.astype(np.int32)
    for axis, d in ((1, dx), (0, dy)):
        if d:
            pad = [(0, 0), (0, 0)]
            pad[axis] = (d + 1, d)
            c = np.cumsum(np.pad(m, pad), axis=axis)
            m = ((np.take(c, range(2 * d + 1, c.shape[axis]), axis=axis) - np.take(c, range(0, c.shape[axis] - 2 * d - 1), axis=axis)) > 0).astype(np.int32)
    return m > 0


def place(card, pics, words):
    """[x, y, size] for the four things"""
    H, W, P = 400, 800, 200                                     # P: room around the card, for the part of a thing that would stick out
    solid = np.zeros((H + 2 * P, W + 2 * P), bool)              # what never moves: the edge (outside the card), the words, the badge
    solid[:] = True
    solid[P + SIDE - 12:P + H - SIDE + 12, P + SIDE:P + W - SIDE] = False
    yy, xx = np.mgrid[0:H, 0:W]
    for x0, y0, x1, y1 in words:
        solid[P + int(y0):P + int(np.ceil(y1)), P + int(x0) - AIR_WORDS + AIR:P + int(np.ceil(x1)) + AIR_WORDS - AIR] = True
    if card.get("free"):
        solid[P:P + H, P:P + W] |= (xx - 757) ** 2 + (yy - 43) ** 2 < 62 ** 2
    others = [(pics["logo"], .5, 0)]                            # what moves with the mouse too: (painted points on the whole card, depth, float)
    out = []
    for i, ((wx, wy), (rw, rh), area) in enumerate(WISH):
        im, d = pics[i], DEPTH[i]
        a = np.asarray(im.getchannel("A")) > 40
        ys, xs = np.where(a)
        bw, bh = (xs.max() - xs.min() + 1) / im.width, (ys.max() - ys.min() + 1) / im.height
        mx, my = ((xs.min() + xs.max() + 1) / 2 / im.width - .5), ((ys.min() + ys.max() + 1) / 2 / im.height - .5)     # the painted part's middle, off the picture's
        block = grown(solid, SWAY_X * d + AIR, SWAY_Y * d + FLOAT + AIR)
        for m, od, of in others:
            block |= grown(m, SWAY_X * abs(d - od) + AIR, SWAY_Y * abs(d - od) + FLOAT + of + AIR)
        far = np.fft.rfft2(block.astype(np.float32))
        size = min(rw / bw, rh / bh, (area / (bw * bh)) ** .5)
        while size > 40:
            m = mask(im, size)
            pad = np.zeros(block.shape, np.float32)
            pad[:m.shape[0], :m.shape[1]] = m
            hits = np.fft.irfft2(far * np.conj(np.fft.rfft2(pad)), block.shape)      # how many painted points would be in the way, for the picture's top left corner anywhere
            n = m.shape[0]
            cy, cx = np.mgrid[0:block.shape[0] - n, 0:block.shape[1] - n]
            px, py = cx - P + n / 2 + mx * size - 400, cy - P + n / 2 + my * size     # where the painted middle would be
            off = np.hypot(px - wx, (py - wy) * 1.3)
            off[hits[:block.shape[0] - n, :block.shape[1] - n] > .5] = 1e9
            at = np.unravel_index(np.argmin(off), off.shape)
            if off[at] < 34:
                break
            size *= .985
        x, y = at[1] - P + n / 2 - 400, at[0] - P + n / 2
        full = np.zeros_like(solid)
        full[at[0]:at[0] + n, at[1]:at[1] + n] = m
        others.append((full, d, FLOAT))
        out.append([round(float(x), 1), round(float(y), 1), round(float(size), 1)])
    return out


def tools():
    """what only the drawing needs; the deploy's computer has none of it until the day a thumbnail is missing"""
    global jinja2, np, Image, sync_playwright
    for go in (0, 1):
        try:
            import jinja2, numpy as np
            from PIL import Image
            from playwright.sync_api import sync_playwright
            return
        except ImportError:
            if go or not os.environ.get("CI"):
                raise
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "playwright", "jinja2", "Pillow"], check=True)


def jpg(ev):
    return os.path.join(STAGE, "cards", "%s-%s.jpg" % (BRAND.lower(), ev))


def square(ev):
    return jpg(ev)[:-4] + "-square.jpg"


GLOW = {"sreday": ("231,56,48", "9,141,207"), "llmday": ("9,141,207", "255,193,7"), "platformday": ("231,56,48", "255,193,7")}     # as in stage.css


def square_html(card):
    """the square: the logo as large as it goes (its thin lines must survive 100 pixels), the city, the day, and the four things whole in a row"""
    def put(im, cx, cy, w, h):
        im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox())
        k, b = min(w / im.width, h / im.height), io.BytesIO()
        im.save(b, "PNG")
        return '<img src="data:image/png;base64,%s" style="left:%.1fpx;top:%.1fpx;width:%.1fpx">' % (base64.b64encode(b.getvalue()).decode(), cx - im.width * k / 2, cy - im.height * k / 2, im.width * k)
    l, r = GLOW[BRAND.lower()]
    city, when = re.match(r"(.*?)\s+(\d{4}\b.*)$", card["title"]).groups()
    pics = put(Image.open(os.path.join(STAGE, "home", "logo.webp")).convert("RGBA"), 400, 234, 520, 368)
    pics += "".join(put(picture(card, i), x, 691, 142, 116) for i, x in zip((0, 1, 3, 2), (127, 309, 491, 673)))
    return """<!doctype html><meta charset="utf-8"><base href="%s"><link rel="stylesheet" href="theme/css/fonts.css"><style>
body{margin:0;width:800px;height:800px;position:relative;overflow:hidden;color:#fff;text-align:center;font-family:Montserrat,sans-serif;background:radial-gradient(62%% 62%% at 16%% 42%%,rgba(%s,.75),rgba(%s,.3) 50%%,rgba(%s,0)),radial-gradient(62%% 62%% at 84%% 42%%,rgba(%s,.75),rgba(%s,.3) 50%%,rgba(%s,0)),#06060d}
img{position:absolute}div{position:absolute;left:0;right:0;line-height:1;white-space:nowrap}
.t{top:442px;font-size:80px;font-weight:800;letter-spacing:-.02em;text-shadow:0 4px 24px rgba(0,0,0,.55)}.d{top:541px;font-size:41px;font-weight:700;text-shadow:0 2px 20px rgba(0,0,0,.7)}
.f{position:absolute;right:-26px;top:-26px;width:176px;height:176px;border-radius:50%%;background:#fff;color:#795c6b;font:800 40px/190px Montserrat,sans-serif;text-indent:-24px}
</style>%s<div class="t">%s</div><div class="d">%s · %s</div>%s""" % (SITE, l, l, l, r, r, r, pics, city, when, card["date"], '<b class="f">FREE</b>' if card.get("free") else "")


def draw_square(pg, ev, card):
    page = square_html(card)
    pg.unroute_all()
    pg.route(SITE + "**/*", serve)
    pg.route(SITE + "square", lambda r: r.fulfill(status=200, body=page, headers={"content-type": "text/html; charset=utf-8"}))
    pg.set_viewport_size({"width": 800, "height": 800})
    pg.goto(SITE + "square", wait_until="load")
    pg.evaluate("Promise.all([document.fonts.load('800 20px Montserrat'),document.fonts.load('700 20px Montserrat'),...[...document.images].map(i=>i.decode())])")
    wide = pg.evaluate("Math.max(...['.t','.d'].map(s=>{const r=document.createRange();r.selectNodeContents(document.querySelector(s));return r.getBoundingClientRect().width}))")
    if wide > 700:                                                               # a very long name: smaller, never cut
        pg.evaluate("k=>['.t','.d'].forEach(s=>{const e=document.querySelector(s);e.style.fontSize=parseFloat(getComputedStyle(e).fontSize)*k+'px'})", 700 / wide)
    Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((1200, 1200), Image.LANCZOS).save(square(ev), quality=88, optimize=True)
    pg.set_viewport_size({"width": 800, "height": 400})


def meta_of(ev):
    path = next(os.path.join(ROOT, d, ev, "metadata.yml") for d in ("", "past") if os.path.isfile(os.path.join(ROOT, d, ev, "metadata.yml")))
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def day_of(meta):
    return re.sub(r",?\s*\d{4}\s*$", "", str(meta.get("date_string") or ""))


def city_of(ev, meta):
    """the city whose things it shows: stage_city, else the city in the folder's name; "" = that city has no pieces yet"""
    for c in (str(meta.get("stage_city") or ""), re.sub(r"^\d{4}-|-q\d$", "", ev)):
        if c and os.path.isfile(os.path.join(STAGE, "city", c, "5.webp")):
            return c
    return ""


def new_card(ev, meta, cards):
    """the words and the things of an event nobody has written a line for"""
    city, quarter = city_of(ev, meta), re.search(r"-q(\d)$", ev)
    before = [c for c in cards.values() if city and c["city"] == city]           # that city had one before: the same name, the same things
    name = re.sub(r"\s+\d{4}\b.*$", "", before[-1]["title"]) if before else str(meta.get("city_name") or re.sub(r"^\d{4}-|-q\d$", "", ev).replace("-", " ").title())
    card = {"city": city, "title": " ".join([name, ev[:4]] + (["Q" + quarter.group(1)] if quarter else [])), "things": list(before[-1]["things"] if before else THINGS if city else OURS)}
    if meta.get("registration_free"):
        card["free"] = True
    return card


def missing(cards):
    """the events from FIRST_YEAR on, finished ones too, that have no thumbnail or one that shows another day or city, or a FREE badge that is no longer true"""
    out = []
    for d in ("", "past"):
        for path in sorted(glob.glob(os.path.join(ROOT, d, "20*", "metadata.yml"))):
            ev = os.path.basename(os.path.dirname(path))
            if not re.match(r"\d{4}-", ev) or int(ev[:4]) < FIRST_YEAR:
                continue
            meta, card = meta_of(ev), cards.get(ev)
            if not day_of(meta):
                continue                                                         # no day yet: nothing to show
            if not card or card["city"] != city_of(ev, meta):
                cards[ev] = new_card(ev, meta, cards)
            elif card.get("at") and card.get("date") == day_of(meta) and os.path.isfile(jpg(ev)) and os.path.isfile(square(ev)) and bool(meta.get("registration_free", card.get("free"))) == bool(card.get("free")):
                continue
            out.append(ev)
    return out


def picture(card, i):
    """thing i of a card, on a square (ours are not all square; stage.css shows them the same way)"""
    im = Image.open(os.path.join(STAGE, *(["city", card["city"]] if card["city"] else ["home"]), "%s.webp" % card["things"][i])).convert("RGBA")
    n = max(im.size)
    sq = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    sq.paste(im, ((n - im.width) // 2, (n - im.height) // 2))
    return sq


def cache_file(card, kind=""):
    """a thumbnail is kept under everything that made it: this file, the template, the styles, the pictures, the words"""
    h = hashlib.sha256(json.dumps([BRAND, card["city"], card["title"], card["date"], card["things"], bool(card.get("free"))]).encode())
    folder = os.path.join(STAGE, *(["city", card["city"]] if card["city"] else ["home"]))
    for f in [os.path.abspath(__file__), os.path.join(HOME, "_templates", "_stage_card.html"), os.path.join(STAGE, "stage.css"), os.path.join(STAGE, "home", "logo.webp")] + [os.path.join(folder, "%s.webp" % n) for n in card["things"]]:
        with open(f, "rb") as fh:
            h.update(hashlib.sha256(fh.read().replace(b"\r\n", b"\n") if not f.endswith(".webp") else fh.read()).digest())
    return os.path.join(CACHE, h.hexdigest()[:24] + kind + ".jpg")


def main():
    with open(DATA, encoding="utf-8") as f:
        cards = json.load(f)
    auto, robot = "--missing" in sys.argv, bool(os.environ.get("CI"))
    todo = missing(cards) if auto else [a for a in sys.argv[1:] if not a.startswith("-")] or list(cards)
    for ev in todo:
        meta = meta_of(ev)
        if ev not in cards:
            cards[ev] = new_card(ev, meta, cards)
        cards[ev]["date"] = day_of(meta)
        if meta.get("registration_free"):
            cards[ev]["free"] = True
        elif "registration_free" in meta:                                        # not in the metadata at all: the line in stage_cards.json decides
            cards[ev].pop("free", None)
        if not cards[ev]["city"]:
            print("%sthe city of %s has no pieces of its own yet: its thumbnail shows ours" % ("::warning::" if robot else "NOTE: ", ev))
    os.makedirs(os.path.join(STAGE, "cards"), exist_ok=True)
    if auto and robot:                                                           # made by an earlier deploy and not in the repo yet
        for ev in [ev for ev in todo if os.path.isfile(cache_file(cards[ev])) and os.path.isfile(cache_file(cards[ev], "-square"))]:
            for kept, to in ((cache_file(cards[ev]), jpg(ev)), (cache_file(cards[ev], "-square"), square(ev))):
                shutil.copyfile(kept, to)
                os.utime(kept)
            todo.remove(ev)
            print("Event thumbnail from the cache: " + os.path.basename(jpg(ev)))
    if not todo:
        print("Event thumbnails: all there")
        return
    try:
        tools()
    except ImportError as e:
        if not auto:
            raise
        print("NOTE: no thumbnail yet for %s; the deploy makes it (here it needs: pip install playwright pillow numpy jinja2 pyyaml; %s)" % (", ".join(todo), e))
        return
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, channel="chrome")
        pg = b.new_page(viewport={"width": 800, "height": 400}, device_scale_factor=2)
        for ev in todo:
            card = cards[ev]
            card["at"] = card.get("at") or [[0, 0, 0]] * 4
            show(pg, card)
            words = pg.evaluate("""() => { const o = document.querySelector('.hxk').getBoundingClientRect(), b = s => { const r = document.createRange(); r.selectNodeContents(document.querySelector(s)); return r.getBoundingClientRect(); };
                const t = b('.hxk-t'), d = b('.hxk-d'); return [[t.left - o.left, t.top - o.top + t.height * .13, t.right - o.left, t.bottom - o.top - (/[gjpqy,]/.test(document.querySelector('.hxk-t').textContent) ? 0 : t.height * .12)], [d.left - o.left, d.top - o.top + d.height * .1, d.right - o.left, d.bottom - o.top]] }""")
            logo = pg.evaluate("""() => { const r = document.querySelector('.hxk-logo').getBoundingClientRect(); return [r.left, r.top, r.width] }""")
            pics = {i: picture(card, i) for i in range(4)}
            lm = mask(Image.open(os.path.join(STAGE, "home", "logo.webp")).convert("RGBA"), logo[2])
            full = np.zeros((800, 1200), bool)
            full[200 + round(logo[1]):200 + round(logo[1]) + lm.shape[0], 200 + round(logo[0]):200 + round(logo[0]) + lm.shape[1]] = lm
            pics["logo"] = full
            card["at"] = place(card, pics, words)
            show(pg, card)
            shot = Image.open(io.BytesIO(pg.screenshot(clip={"x": 0, "y": 0, "width": 800, "height": 400}))).convert("RGB")
            shot.resize((1200, 600), Image.LANCZOS).save(jpg(ev), quality=92, subsampling=0, optimize=True)
            draw_square(pg, ev, card)
            if robot:
                os.makedirs(CACHE, exist_ok=True)
                shutil.copyfile(jpg(ev), cache_file(card))
                shutil.copyfile(square(ev), cache_file(card, "-square"))
            print("%-34s %-26s %-12s %s  %d KB" % (os.path.basename(jpg(ev)), card["title"], card["date"], card["at"], os.path.getsize(jpg(ev)) // 1024))
        b.close()
    if robot:                                                                    # the deploy changes no file of the repo but the pictures it needs
        return
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in cards.items()) + "\n}\n")


if __name__ == "__main__":
    main()
