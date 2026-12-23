"""Split the event cards of the front page into two layers, so the city moves behind words that stand still (Marek 2026-12-23).

    python _assets/event-cards/split_cards.py [card ...]          from the root of the repo; no name = every card
    python _assets/event-cards/split_cards.py --missing           only the cards that have no layers yet or whose picture changed. The Makefile runs this before every build, so a new card moves by itself
    ... --sheet out.png                                           also draws each card with the city at both ends of its slide: look at it before committing
    python _assets/event-cards/split_cards.py <card> --under <picture>      the same card without the FREE disc: what the disc hides cannot be guessed

A card (home/assets/images/events/<name>.png, 800 x 400) is one flat picture. This writes into pan/ beside it
    <name>.<sha>-city.webp     the card without its words, 40 pixels wider on both sides
    <name>.<sha>-words.webp    logo, title, date and the FREE disc, transparent around them
Laid over each other they are the card again, so nothing jumps when they take over from the picture (the first time the mouse is on it: home/_templates/index.html).
<sha> comes from the card's own bytes: change the card and its old layers are not used any more. Without layers a card simply stays still.

Where the words are is found by itself. A card that needs help has a line in cards.json here:
    words   the boxes of the words (left, top, right, bottom), typed, when a tower comes too close to them
    gone    boxes inside them that belong to neither layer (a mast that ran through a letter)
    sky     what has to stay empty beyond the left or right edge: rows (top, bottom), or a box (top, bottom, from, to) with from and to counted away from the edge; "mirror" keeps all of it
Beyond the edge the drawing goes on as its mirror image. A landmark close to the edge would stand there twice, so above the highest thing that touches the edge there is only sky.
Commit the two files with the card. Only needs Pillow, like the rest of the build; never stops it.
"""
import glob, hashlib, json, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

W, H = 800, 400
SIDE = 40                      # how far the city can slide: 5% of the card each way
SHADE = .7                     # how much a tower steps back behind the letters
TOUCH = 10                     # how much brighter than the ground something at the very edge has to be to count as drawn
ENDS = ('.png', '.jpg', '.jpeg')
HERE = os.path.dirname(os.path.abspath(__file__))


def grey(im, how=max):
    r, g, b = im.split()
    f = ImageChops.lighter if how is max else ImageChops.darker
    return f(f(r, g), b)


def rough_ground(im):
    """The card's colour without anything drawn on it: the darkest pixel around, smoothed."""
    s = im.filter(ImageFilter.MinFilter(5)).resize((W // 4, H // 4), Image.NEAREST).filter(ImageFilter.MinFilter(9))
    return s.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BICUBIC)


def drawn(im, least):
    """What is brighter than the ground, as a black and white mask."""
    return grey(ImageChops.subtract(im, rough_ground(im))).point(lambda v: 255 if v >= least else 0)


def runs(flags, gap):
    """Runs of true values; runs closer than `gap` are one."""
    out = []
    for i, f in enumerate(flags):
        if not f:
            continue
        if out and i - out[-1][1] <= gap:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def disc(im):
    """The FREE disc in the top right corner: (x, y, radius), or None."""
    g = grey(im, min)
    if g.getpixel((W - 4, 6)) < 240:
        return None
    px = g.load(); pts = []

    def edge(line, at):                       # where the white begins, between two pixels
        i = next((i for i in range(1, len(line) - 9) if line[i] >= 150 and min(line[i + 1:i + 9]) >= 240), None)
        if i:
            pts.append(at(i - (line[i] - 150) / max(1, line[i] - line[i - 1])))
    for y in range(2, 90, 3):
        edge([px[x, y] for x in range(600, W)], lambda i: (600 + i, y))
    for x in range(690, W, 3):
        edge([px[x, y] for y in range(180, 40, -1)], lambda i: (x, 180 - i))
    for _ in range(3):                        # least squares circle, x2 + y2 = 2ax + 2by + c; then again without the points a tower pushed out
        s = [[0.0] * 4 for _ in range(3)]
        for x, y in pts:
            r = (2 * x, 2 * y, 1, x * x + y * y)
            for i in range(3):
                for j in range(4):
                    s[i][j] += r[i] * r[j]
        for i in range(3):
            p = max(range(i, 3), key=lambda k: abs(s[k][i])); s[i], s[p] = s[p], s[i]
            for k in range(3):
                if k != i:
                    f = s[k][i] / s[i][i]; s[k] = [u - f * v for u, v in zip(s[k], s[i])]
        a, b, c = (s[i][3] / s[i][i] for i in range(3)); r = (c + a * a + b * b) ** .5
        off = sorted(abs(((x - a) ** 2 + (y - b) ** 2) ** .5 - r) for x, y in pts)
        lim = max(.6, 2.5 * off[len(off) // 2])
        pts = [q for q in pts if abs(((q[0] - a) ** 2 + (q[1] - b) ** 2) ** .5 - r) <= lim]
    return round(a, 2), round(b, 2), round(r, 2)


def round_mask(x, y, r):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=255)
    return m


def find_words(im, m=5):
    """The boxes of logo, title and date (left, top, right, bottom), `m` pixels wider than the letters."""
    lit = drawn(im, 40)
    mid = lit.crop((330, 0, 490, H))
    lines = runs([mid.crop((0, y, 160, y + 1)).getbbox() is not None for y in range(H * 7 // 10)], 4)
    lines = [l for l in lines if l[1] - l[0] >= 9]
    # the date is the first low line under a high one; everything above it is words, everything below the city
    last = next((i for i in range(1, len(lines)) if lines[i][1] - lines[i][0] <= 27 and lines[i - 1][1] - lines[i - 1][0] >= 24), min(2, len(lines) - 1))
    lines = lines[:last + 1]

    def span(l, c, gap):
        col = lit.crop((0, l[0], W, l[1] + 1))
        cols = [col.crop((x, 0, x + 1, col.height)).getbbox() is not None for x in range(W)]
        return min(runs(cols, gap), key=lambda r: 0 if r[0] <= c <= r[1] else min(abs(r[0] - c), abs(r[1] - c)))

    # the widest space between two words: 11 pixels in a date, 18 in a title, 16 in a logo
    d = span(lines[-1], W // 2, 14)
    centre = (d[0] + d[1]) / 2
    boxes = []
    for i, l in enumerate(lines):
        a, b = d if i == len(lines) - 1 else span(l, centre, 19 if i == len(lines) - 2 else 26)
        if i == len(lines) - 2 and abs((centre - a) - (b - centre)) > 8:      # a tower stands too close on one side: words are centred, so the other side knows
            half = min(centre - a, b - centre)
            a, b = round(centre - half), round(centre + half)
        side = m if m > 5 else 3
        boxes.append((a - side, l[0] - m, b + side, l[1] + m))
        if i == len(lines) - 2:
            boxes.append((b - 62, l[1], b - 20, l[1] + 10))       # the tail of the Q in "2027 Q1" hangs below the title
    return boxes


def fill(im, hole):
    """Close the holes with the colours around them: halve the picture until they are gone, then come back up."""
    rgba = im.convert('RGBA'); rgba.putalpha(ImageChops.invert(hole))
    steps = [rgba]
    while min(steps[-1].size) > 1 and steps[-1].getchannel('A').getextrema()[0] < 255:
        w, h = steps[-1].size
        s = steps[-1].resize(((w + 1) // 2, (h + 1) // 2), Image.BOX)
        s.putalpha(s.getchannel('A').point(lambda v: min(255, v * 4)))     # a corner of known colour is enough
        steps.append(s)
    out = steps[-1].convert('RGB')
    for s in reversed(steps[:-1]):
        out = Image.composite(s.convert('RGB'), out.resize(s.size, Image.BICUBIC), s.getchannel('A'))
    return out


def skyline(ink):
    """The row above which there is only sky, for each column beyond the edge. It starts at the highest thing that touches the edge and goes on along a roof or a cable, but not up the wall of a tower:
    what stands clear of the edge would be there twice."""
    n = ink.crop((0, 0, 4, H)).resize((1, H), Image.BOX).tobytes()
    n = [max(n[y], min(n[max(0, y - 1)], n[min(H - 1, y + 1)])) for y in range(H)]            # two thin cables with a gap between them are one thing
    line = next((y for y in range(H - 4) if min(n[y:y + 4]) >= TOUCH), H)
    px = ink.filter(ImageFilter.GaussianBlur(1)).load(); out = []
    for x in range(SIDE):
        up = next((y for y in range(max(0, line - 3), line) if px[x, y] >= TOUCH), None)
        if up is not None and not any(px[x, y] >= TOUCH for y in range(max(0, up - 12), up)):
            line = up
        out.append(line)
    return out


def edge(city, plain, side, sky):
    """The SIDE columns beyond one edge: the drawing mirrored, so nothing breaks off there, and only sky above it. `sky`: more to leave out, or "mirror": leave nothing out."""
    if side == 'right':
        city, plain = (i.transpose(Image.FLIP_LEFT_RIGHT) for i in (city, plain))
    city, plain = (i.crop((1, 0, SIDE + 1, H)) for i in (city, plain))
    keep = Image.new('L', (SIDE, H), 255); d = ImageDraw.Draw(keep)
    if sky == 'mirror':
        sky, lines = [], []
    else:
        lines = skyline(grey(ImageChops.difference(city, plain)))
    for x, line in enumerate(lines):
        if x > 2 and line > 2:                                  # the first pixels stay: haze at the edge runs out softly
            d.line((x, 0, x, line - 2), fill=0)
    for t, u, *x in sky:
        d.rectangle((x[0] if x else 0, t, x[1] if x else SIDE, u), fill=0)
    out = Image.composite(city, plain, keep.filter(ImageFilter.GaussianBlur(2)))
    return out if side == 'right' else out.transpose(Image.FLIP_LEFT_RIGHT)


def trim(city):
    """A row at the very top or bottom that is nothing like the ones beside it (the card was cut a pixel too late) would be a line across the picture once the city moves up or down: it gets the row beside it."""
    light = lambda y: ImageStat.Stat(city.crop((0, y, W, y + 1)).convert('L')).mean[0]
    for y, step in ((0, 1), (H - 1, -1)):
        beside = light(y + step)
        if abs(light(y) - beside) > 40 and abs(beside - sum(light(y + step * k) for k in (3, 4, 5)) / 3) < 15:
            city.paste(city.crop((0, y + step, W, y + step + 1)), (0, y))
    return city


def picture(path):
    """The card as the page shows it. The layers carry no colour profile, no holes and no turn, so a card with one of them would change under the mouse: it stays still."""
    im = Image.open(path)
    if b'sRGB' not in (im.info.get('icc_profile') or b'sRGB').replace(b'\0', b''):
        raise ValueError('has a colour profile of its own: save it as sRGB')
    if im.getexif().get(274, 1) != 1:
        raise ValueError('is turned by a note in the file: save it upright')
    if ('A' in im.mode or 'transparency' in im.info) and im.convert('RGBA').getchannel('A').getextrema()[0] < 255:
        raise ValueError('is see-through')
    return im.convert('RGB')


def split(path, boxes=None, under=None, sky=None, gone=None):
    im = picture(path)
    if im.size != (W, H):
        raise ValueError('is %d x %d, not %d x %d' % (im.size + (W, H)))
    free = disc(im)
    m, least = (10, 20) if path.lower().endswith(('.jpg', '.jpeg')) else (5, 14)          # a JPEG is grainy around everything bright
    boxes = [tuple(b) for b in boxes or find_words(im, m)]
    zone = Image.new('L', (W, H), 0); d = ImageDraw.Draw(zone)
    for b in boxes:
        d.rectangle(b, fill=255)
    art = drawn(im, least); lost = zone; whole = im
    if free:
        x, y, r = free
        hole = round_mask(x, y, r + 1.6)
        if under:
            whole = Image.composite(under, im, hole); art = drawn(whole, least)
        lost = ImageChops.lighter(zone, hole)
    # the card's colours and grain without anything drawn on them, then the city back on top
    plain = fill(whole, ImageChops.lighter(zone if under else lost, art.filter(ImageFilter.MaxFilter(5))))
    city = Image.composite(plain, whole, zone if under else lost)
    # words: what has to lie over the city to give the card again, as see-through as possible
    out = bytearray(W * H * 4); C, B = im.tobytes(), city.tobytes()
    for i, v in enumerate(zone.tobytes()):
        if not v:
            continue
        c, g = C[i * 3:i * 3 + 3], B[i * 3:i * 3 + 3]
        a = min(255, round(max((p - q) / (255 - q) if q < 255 else 0 for p, q in zip(c, g)) * 255))
        if a > 5:
            out[i * 4:i * 4 + 4] = bytes((*(max(0, min(255, round(q + (p - q) * 255 / a))) for p, q in zip(c, g)), a))
    words = Image.frombytes('RGBA', (W, H), bytes(out))
    real = words.getchannel('A').filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 60 else 0)       # grain is not a word
    for q in gone or []:
        ImageDraw.Draw(real).rectangle(tuple(q), fill=0)
    words.putalpha(ImageChops.multiply(words.getchannel('A'), real))
    # a soft shade in the card's own colour under the letters: nothing to see on the plain ground, and a tower that slides behind them steps back
    ink = ImageChops.multiply(words.getchannel('A').point(lambda v: 255 if v > 60 else 0), zone)
    soft = ink.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5)).point(lambda v: round(v * SHADE))
    shade = plain.convert('RGBA'); shade.putalpha(soft)
    words = Image.alpha_composite(shade, words)
    if free:                                  # the disc: its inside as it is, its rim drawn as the circle it is
        x, y, r = free; k = 8
        rim = Image.new('L', (170 * k, 130 * k), 0); ox = W - 170
        ImageDraw.Draw(rim).ellipse([(x - r + .5 - ox) * k, (y - r + .5) * k, (x + r + .5 - ox) * k, (y + r + .5) * k], fill=255)
        mask = Image.new('L', (W, H), 0); mask.paste(rim.resize((170, 130), Image.BOX), (ox, 0))
        badge = Image.composite(im, Image.new('RGB', (W, H), 'white'), round_mask(x, y, r - 3)).convert('RGBA'); badge.putalpha(mask)
        words = Image.alpha_composite(words, badge)
    sky = sky or {}; city = trim(city)
    wide = Image.new('RGB', (W + 2 * SIDE, H)); wide.paste(city, (SIDE, 0))
    wide.paste(edge(city, plain, 'left', sky.get('left') or []), (0, 0))
    wide.paste(edge(city, plain, 'right', sky.get('right') or []), (W + SIDE, 0))
    return wide, words, boxes, free


def lay(wide, words, slide=0):
    """The card as the page shows it, with the city moved by `slide` pixels."""
    out = wide.crop((SIDE - slide, 0, SIDE - slide + W, H)).convert('RGBA')
    return Image.alpha_composite(out, words).convert('RGB')


def names(path):
    with open(path, 'rb') as f:
        sha = hashlib.sha1(f.read()).hexdigest()[:8]
    base = os.path.join(os.path.dirname(path), 'pan', os.path.splitext(os.path.basename(path))[0] + '.' + sha)
    return base + '-city.webp', base + '-words.webp'


def trouble(path, wide, words, boxes, free, under, typed):
    """Why these layers are not good enough to go on the page without anybody looking, or nothing."""
    im = picture(path)
    off = ImageChops.difference(im, lay(wide, words))
    if max(ImageStat.Stat(off).mean) > 1.5 or grey(off.filter(ImageFilter.BoxBlur(8))).getextrema()[1] > 16:       # good cards stay under 10, a lost letter is above 50
        return 'the two layers do not give the card again'
    if typed:
        return None
    tails = [b for b in boxes if b[2] - b[0] < 50]; lines = [b for b in boxes if b not in tails]
    if not 2 <= len(lines) <= 3 or any(b[2] - b[0] > 640 or b[3] - b[1] > 110 for b in lines):
        return 'the words were not found: type their boxes into cards.json'
    lit = drawn(im, 40)
    for a, t, b, u in lines:                                    # the rim of a box is empty when only words are in it
        rim = Image.new('L', (W, H), 0); d = ImageDraw.Draw(rim)
        d.rectangle((a, t, b, u), fill=255); d.rectangle((a + 2, t + 2, b - 2, u - 2), fill=0)
        for q in tails:
            d.rectangle(q, fill=0)
        if ImageChops.multiply(lit, rim).histogram()[255] > 6:
            return 'something else stands in the box of the words: type the boxes into cards.json'
    if free and not under:
        x, y, r = free
        rim = ImageChops.subtract(round_mask(x, y, r + 7), round_mask(x, y, r + 3))
        if ImageStat.Stat(drawn(im, 40), rim).mean[0] > 12:
            return 'the FREE disc hides part of a tower: give the card without the disc with --under'
    return None


def card(path, under=None, sheet=None, alone=False):
    name = os.path.splitext(os.path.basename(path))[0]
    try:
        with open(os.path.join(HERE, 'cards.json'), encoding='utf-8') as f:
            hint = json.load(f).get(name) or {}
    except (OSError, ValueError):
        hint = {}
    wide, words, boxes, free = split(path, hint.get('words'), under, hint.get('sky'), hint.get('gone'))
    why = trouble(path, wide, words, boxes, free, under, bool(hint.get('words')))
    if why and alone:
        return '%s stays still: %s' % (name, why)
    a, b = names(path); os.makedirs(os.path.dirname(a), exist_ok=True)
    wide.save(a, quality=90, method=6); words.save(b, quality=90, alpha_quality=100, method=6)
    now = [n for p in glob.glob(glob.escape(os.path.splitext(path)[0]) + '.*') if p.lower().endswith(ENDS) for n in names(p)]
    for old in glob.glob(os.path.join(glob.escape(os.path.dirname(a)), glob.escape(name) + '.*.webp')):
        if old not in now:
            os.remove(old)                     # layers of an earlier picture of this card
    if sheet is not None:
        sheet += [(name + '   mouse on the right', lay(wide, words, -SIDE)), (name + '   mouse on the left', lay(wide, words, SIDE))]
    return '%s: %d + %d kB%s' % (name, os.path.getsize(a) // 1024, os.path.getsize(b) // 1024, '   LOOK: ' + why if why else '')


def main(args):
    under = sheet = None; alone = '--missing' in args
    if '--under' in args:
        i = args.index('--under'); under = Image.open(args[i + 1]).convert('RGB'); del args[i:i + 2]
    if '--sheet' in args:
        i = args.index('--sheet'); sheet, out = [], args[i + 1]; del args[i:i + 2]
    asked = [a for a in args if not a.startswith('--')]
    cards = sorted(p for p in glob.glob('home/assets/images/events/*') if p.lower().endswith(ENDS))
    if asked:
        cards = [p for p in cards if os.path.splitext(os.path.basename(p))[0] in asked]
        if len(cards) != len(set(asked)):
            print('no such card: %s' % ', '.join(sorted(set(asked) - {os.path.splitext(os.path.basename(p))[0] for p in cards})))
    if under and len(cards) != 1:
        return print('--under goes with one card')
    for p in cards:
        try:
            if alone and all(os.path.exists(n) for n in names(p)):
                continue
            print(card(p, under, sheet, alone))
        except Exception as e:                                  # noqa: BLE001 - a card without layers stays still, the site is built anyway
            print('%s stays still: %s' % (os.path.basename(p), e))
    if sheet:
        w = Image.new('RGB', (1610, len(sheet) // 2 * 420), 'white'); d = ImageDraw.Draw(w)
        for i, (t, im) in enumerate(sheet):
            w.paste(im, (i % 2 * 810, i // 2 * 420)); d.text((i % 2 * 810 + 4, i // 2 * 420 + 403), t, fill='black')
        w.save(out)


if __name__ == '__main__':
    main(sys.argv[1:])
