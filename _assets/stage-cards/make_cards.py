"""The pictures of the event cards "on stage" (Marek 2026-12-23): home page, link previews (LinkedIn, WhatsApp, Slack ...), Hello slides, media kit.

    python _assets/stage-cards/make_cards.py [event ...]      from the root of the repo; no event = every one in home/stage_cards.json

A new card: put the event into home/stage_cards.json with city (a folder of home/assets/stage/city), title, things (four of the city's pictures 0 to 5: big left, small left, big right,
small right) and free (true = the FREE badge), run this, LOOK AT THE PICTURE, and point the event's photo_url in home/metadata.yml at it. The day comes from the event's own metadata.yml:
when a date moves, run this again (the home build warns when a card shows another day than the event). Pick things that stand out from the light behind them: a red bus on the blue side.

What it does for each event: finds the biggest size at which every thing stays clear of the words, the logo, the badge, the edge and the others, also while it floats and follows the mouse, writes
the places down ("at": middle x and y, size, in 800ths of the card's width) and photographs home/_templates/_stage_card.html with assets/stage/stage.css:
    home/assets/stage/cards/<brand>-<event>.jpg       1200 x 600, for the pages and the link previews (photo_url)
    home/assets/images/events/<brand>-<event>.png     800 x 400, the address cards always had: media kit, links from outside
Needs Chrome and: pip install playwright pillow numpy jinja2 pyyaml. The same file in the SREday, LLMday and PLATFORMday repos.
"""
import io, json, os, re, sys
from urllib.parse import unquote, urlsplit
import jinja2, numpy as np, yaml
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOME = os.path.join(ROOT, "home")
DATA = os.path.join(HOME, "stage_cards.json")
with open(os.path.join(HOME, "metadata.yml"), encoding="utf-8") as _f:
    BRAND = yaml.safe_load(_f)["brand_name"]
SITE = "http://card.test/"
DEPTH = (1.1, 1.4, 1.2, 1.3)                 # --d of the four things in stage.css
SWAY_X, SWAY_Y, FLOAT = 7, 4.5, 5            # how far a thing goes with the mouse (times its depth) and floats, in 800ths
AIR = 4                                      # what stays free at the very least,
AIR_WORDS = 11                               # and beside the words
SIDE = 9                                     # the outermost strip stays empty: LinkedIn shows link pictures a little narrower than 2:1
# where each thing would like to be (middle), the largest room it may take (width, height) and the largest area it may cover
WISH = [((-262, 122), (222, 206), 34000), ((-300, 316), (166, 142), 14500), ((262, 126), (222, 206), 34000), ((300, 316), (166, 142), 14500)]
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
    solid[P:P + H, P + SIDE:P + W - SIDE] = False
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


def main():
    with open(DATA, encoding="utf-8") as f:
        cards = json.load(f)
    todo = [a for a in sys.argv[1:] if not a.startswith("-")] or list(cards)
    if [ev for ev in todo if ev not in cards]:
        sys.exit("not in home/stage_cards.json: " + ", ".join(ev for ev in todo if ev not in cards))
    os.makedirs(os.path.join(HOME, "assets", "stage", "cards"), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, channel="chrome")
        pg = b.new_page(viewport={"width": 800, "height": 400}, device_scale_factor=2)
        for ev in todo:
            card = cards[ev]
            meta = next(os.path.join(ROOT, d, ev, "metadata.yml") for d in ("", "past") if os.path.isfile(os.path.join(ROOT, d, ev, "metadata.yml")))
            with open(meta, encoding="utf-8") as f:
                card["date"] = re.sub(r",?\s*\d{4}\s*$", "", str(yaml.safe_load(f)["date_string"]))
            card["at"] = card.get("at") or [[0, 0, 0]] * 4
            show(pg, card)
            words = pg.evaluate("""() => { const o = document.querySelector('.hxk').getBoundingClientRect(), b = s => { const r = document.createRange(); r.selectNodeContents(document.querySelector(s)); return r.getBoundingClientRect(); };
                const t = b('.hxk-t'), d = b('.hxk-d'); return [[t.left - o.left, t.top - o.top + t.height * .13, t.right - o.left, t.bottom - o.top - (/[gjpqy,]/.test(document.querySelector('.hxk-t').textContent) ? 0 : t.height * .12)], [d.left - o.left, d.top - o.top + d.height * .1, d.right - o.left, d.bottom - o.top]] }""")
            logo = pg.evaluate("""() => { const r = document.querySelector('.hxk-logo').getBoundingClientRect(); return [r.left, r.top, r.width] }""")
            pics = {i: Image.open(os.path.join(HOME, "assets", "stage", "city", card["city"], "%d.webp" % n)).convert("RGBA") for i, n in enumerate(card["things"])}
            lm = mask(Image.open(os.path.join(HOME, "assets", "stage", "home", "logo.webp")).convert("RGBA"), logo[2])
            full = np.zeros((800, 1200), bool)
            full[200 + round(logo[1]):200 + round(logo[1]) + lm.shape[0], 200 + round(logo[0]):200 + round(logo[0]) + lm.shape[1]] = lm
            pics["logo"] = full
            card["at"] = place(card, pics, words)
            show(pg, card)
            shot = Image.open(io.BytesIO(pg.screenshot(clip={"x": 0, "y": 0, "width": 800, "height": 400}))).convert("RGB")
            name = "%s-%s" % (BRAND.lower(), ev)
            jpg = os.path.join(HOME, "assets", "stage", "cards", name + ".jpg")
            shot.resize((1200, 600), Image.LANCZOS).save(jpg, quality=92, subsampling=0, optimize=True)
            png = os.path.join(HOME, "assets", "images", "events", name + ".png")
            shot.resize((800, 400), Image.LANCZOS).save(png, optimize=True)
            print("%-34s %-26s %-12s %s  %d + %d KB" % (name, card["title"], card["date"], card["at"], os.path.getsize(jpg) // 1024, os.path.getsize(png) // 1024))
        b.close()
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in cards.items()) + "\n}\n")


if __name__ == "__main__":
    main()
