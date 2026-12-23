"""The clock of an event, one rule for the whole site: when is it over, and when do its talk videos open.

Over (Marek 2026-10-15): its metadata.yml says event_state: after, or a full 24 hours have passed since the end of its last
day (`days` long), in the event's own timezone (the offset in start_time). The ticket buttons do not wait for the 24 hours:
the event page takes them away itself at `ends` (_event_template/_templates/_base.html).
Videos (Marek 2026-11-27): the talks are public on YouTube 5 weeks after the event; until then every Watch and Playlist
button stands in light blue and says in how many days.

Read by the event pages and the home page (their generate.py), archive_events.py and site_stats.py, so no page calls an
event past while another still sells it, and the home page and the event page show the same Playlist button."""
import datetime
import re
import urllib.parse

GRACE = datetime.timedelta(hours=24)


def ends(meta):
    """The midnight that closes the event's last day, in its own timezone; None when start_time is missing or unreadable."""
    try:
        start = datetime.datetime.fromisoformat(str(meta.get("start_time") or ""))
    except ValueError:
        return None
    try:
        days = max(1, int(meta.get("days") or 1))
    except (TypeError, ValueError):
        days = 1
    return datetime.datetime.combine(start.date() + datetime.timedelta(days=days), datetime.time(0, 0),
                                     start.tzinfo or datetime.timezone.utc)


def over(meta):
    if str(meta.get("event_state") or "").strip() == "after":
        return True
    end = ends(meta)
    return end is not None and datetime.datetime.now(datetime.timezone.utc) >= end + GRACE


def videos_at(meta):
    """The moment the talk videos open: video_release in metadata.yml (an ISO time, the LIVE factory writes it), else 35 days
    after the first day at 09:00 in the event's own timezone. None when there is no date to count from."""
    try:
        release = str(meta.get("video_release") or "").strip()
        if release:
            at = datetime.datetime.fromisoformat(release.replace("Z", "+00:00"))
            return at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)
        start = datetime.datetime.fromisoformat(str(meta.get("start_time") or ""))
    except ValueError:
        return None
    return datetime.datetime.combine(start.date() + datetime.timedelta(days=35), datetime.time(9, 0),
                                     start.tzinfo or datetime.timezone.utc)


def playlist(links, title):
    """The Playlist button of an event whose youtube_playlist nobody typed: its talk videos as one YouTube list with the event's
    name (YouTube takes 50). Empty when there are no videos."""
    ids = []
    for link in links:
        m = re.search(r"(?:youtu\.be/|[?&]v=|/embed/|/live/|/shorts/)([\w-]{11})(?![\w-])", str(link or ""))
        if m and m.group(1) not in ids:
            ids.append(m.group(1))
    if not ids:
        return ""
    return "https://www.youtube.com/watch_videos?video_ids=%s&title=%s" % (",".join(ids[:50]), urllib.parse.quote(str(title or "")))
