"""The Sponsor and Partner strips are the same on SREday, LLMday and PLATFORMday (Marek 2026-12-23: "make sure to put all sponsors and partners lists the
same"). Each front page publishes the list of the logos in its own repo (sponsors/list.json); while a front page is built it takes from the other two what it
does not have itself. So a logo dropped into one repo runs on all three sites after their next build, every night at the latest.

Only the built site gets the picture, no repo changes. A site that does not answer, or not within WAIT seconds, is skipped, and so is a picture that does not
open: the strips then show what this repo has. A logo that has to go, or a new version of one, still goes through all three repos, like partners.yaml.
SKIP_SHARED_LOGOS=1 leaves the other sites alone. The same file in the three repos."""
import io, json, os, re, threading, time, urllib.parse, urllib.request

SITES = {"sreday": "https://www.sreday.com/", "llmday": "https://www.llmday.com/", "platformday": "https://www.platformday.com/"}
NAME = re.compile(r"^\w[\w .@+-]{0,80}\.(png|jpg)$", re.I)
WAIT, MOST, MANY = 45, 2_000_000, 60      # seconds for both sites together, bytes for one picture, new logos from one site


def _key(name):
    return os.path.splitext(name.lower())[0]                            # acme.png here and Acme.jpg there are one company


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=6) as r:
        data = r.read(MOST + 1)
    if len(data) > MOST:
        raise ValueError("over %d bytes" % MOST)
    return data


def _opens(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    if im.format not in ("PNG", "JPEG"):
        raise ValueError("not a PNG or JPEG")
    im.load()                                                           # stops at a picture that came only half


def _ask(home, have, got):
    """Fills `got` with (kind, name, picture) for what is on that site and not here. Runs beside the build, which stops waiting after WAIT seconds."""
    try:
        theirs = json.loads(_get(home + "sponsors/list.json"))
        todo = [(kind, n) for kind in ("sponsors", "partners") for n in theirs.get(kind) or [] if isinstance(n, str) and NAME.match(n) and _key(n) not in have]
    except Exception as e:                                              # noqa: BLE001 - never stops a build
        return got.append((None, "its list was not read (%s)" % e, None))
    for kind, name in todo[:MANY]:
        try:
            data = _get(home + "sponsors/" + urllib.parse.quote(name))
            _opens(data)
            got.append((kind, name, data))
        except Exception as e:                                          # noqa: BLE001 - this one is left out, the others still come
            got.append((None, "%s was left out (%s)" % (name, e), None))
    got.append((None, "", None))


def share(site, folder, sponsors, partners, hidden):
    """sponsors, partners: file names from this repo, sorted; hidden: names that never run. Writes folder/list.json and returns both lists with the other
    sites' logos added (their files land in `folder`)."""
    lists = {"sponsors": list(sponsors), "partners": list(partners)}
    with open(os.path.join(folder, "list.json"), "w", encoding="utf-8") as f:
        json.dump(lists, f, ensure_ascii=False)
    have = {_key(n) for n in [*lists["sponsors"], *lists["partners"], *hidden]}
    asked = []
    for other, home in SITES.items():
        if other != site and not os.environ.get("SKIP_SHARED_LOGOS"):
            got = []
            t = threading.Thread(target=_ask, args=(home, frozenset(have), got), daemon=True)
            t.start()
            asked.append((other, t, got))
    end = time.monotonic() + WAIT
    for other, t, got in asked:
        t.join(max(0, end - time.monotonic()))
        if t.is_alive():
            print("  %s was too slow with its logos, going on without the rest" % other)
        for kind, name, data in list(got):
            if kind is None:
                if name:
                    print("  the logos of %s: %s, going on without" % (other, name))
            elif _key(name) not in have:
                with open(os.path.join(folder, name), "wb") as f:
                    f.write(data)
                have.add(_key(name))
                lists[kind].append(name)
                print("  %s runs here too, its file comes from %s: add it to sponsors/ in this repo" % (name, other))
    return sorted(lists["sponsors"], key=str.lower), sorted(lists["partners"], key=str.lower)
