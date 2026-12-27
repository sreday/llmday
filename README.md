# LLMday

In-person conferences for Large Language Models, Agents & AI Systems.

## Where the events are

- Upcoming and running events are the dated folders at the top.
- Finished events are in `past/`, e.g. `past/<event>/`. They keep every feature: edit them there (talks.csv, videos, metadata toggles), and they are rebuilt on every deploy. Their URLs don't change (`llmday.com/<event>/`).
- `make archive` moves events that ended more than 24 h ago into `past/` (`make archive DRY=1` only lists them). Commit and push after.
- An upload into an event's old top-level folder after it moved stops the build with a message saying which files to move into `past/`.


## Running locally

```sh
# if needed
make env
source env/bin/activate

make deps

# builds all years
make

# runs a small script to serve the pages with python
make serve
```

## Adding a new conference

1. Copy over the template (`_event_template`) to a new folder
    1. The name needs to follow the pattern `YYYY-location-qX`
    1. Let's say we add `2026-tokyo-q1`
1. Modify the `2026-tokyo-q1/metadata.yaml` file:
    1. Update the location, time, date
    1. Update the `2026-tokyo-q1/_db/talks.csv` file
1. Update the venue info
    1. Modify the address in `2026-tokyo-q1/_templates/venue.html`
    1. Upload/copy the 3 venue photos to `2026-tokyo-q1/assets/images/venue`
1. Update the luma event
    1. Don't change the embeds in `2026-tokyo-q1/_templates/tickets.html`
    1. Change the `luma_evt` field in `home/metadata.yaml`
1. Update the hero pictures
    1. Add the pictures to `photos`
    1. List the relevant ones in `2026-tokyo-q1/metadata.yaml`
1. Add the conference to the home page
    1. Upload the splash screen
        1. Put it in `assets/images/events/llmday-2026-tokyo-q1.png`
    1. Modify the `home/metadata.yaml` file:
        1. Add a new item to the events list
        1. Make sure the url matches the format, e.g `2026-tokyo-q1`
        1. The `photo_url` card image is the event's card on the home page, its artwork on `/<event>/teasers/` (Media kit) and its splash card on the last Hello slide
        1. Under the mouse the city on the card slides behind its words. The two layers for that make themselves before every build; better run `python _assets/event-cards/split_cards.py <card> --sheet look.png`, look, and commit `home/assets/images/events/pan/` with the card
1. The event's thumbnail makes itself (events from 2027 on; the older ones got theirs by hand on December 24 2026, see below for how): the link preview of all its pages (WhatsApp, Slack, LinkedIn ...) and a download on `/<event>/teasers/` (Media kit)
    1. Before every build `_assets/stage-cards/make_cards.py --missing` makes the ones that are missing, or that show an old day, from the event's `metadata.yml` (day, city, `registration_free`)
    1. The four things on it come from the city's pieces (`home/assets/stage/city/<stage_city>/`: six pictures, `0.webp` to `5.webp`, and `<stage_city>.bin` with their 3D models; without the `.bin` the header shows the pictures, floating, as it does on phones); a city that has none shows our own (terminal, graph ...) until it has
    1. To choose the things or the words: `python _assets/stage-cards/make_cards.py 2027-tokyo-q1`, edit its line in `home/stage_cards.json`, run it again, look at the picture, commit both

```yaml
events:

  - name: LLMday Tokyo 2026 Q1
    location: Tokyo, Japan
    photo_url: ./assets/images/events/llmday-2026-tokyo-q1.png
    url: ./2026-tokyo-q1/
...
```

## talks.csv status column

| status | on the site | /status/ |
|---|---|---|
| `talk` | regular session in its track | counted |
| `keynote` | plenary at the start of its day (first track, the other tracks wait), with a KEYNOTE pill - no `Keynote:` title prefix needed | counted |
| `workshop` | session in its track with a WORKSHOP pill (a `2h Workshop:` style prefix is stripped from the title) | counted |
| `draft` | left out of the build: no schedule entry, no talk page, not in the sitemap | shown as "+ N draft" and a faded bar segment, never in the % or health; still linted in Data checks |
| anything else (`declined`, ...) | hidden | "unknown status" warning |

Older sheets keep working: `confirmed` (or anything containing it) = `talk`, anything containing `keynote` = `keynote`,
and a `Keynote:` title prefix still gives the pill on any live row. The rules live in `talk_kind()` in
`_event_template/_build/generate.py`, `_talk_kind()` in `home/_build/generate.py` and `live()` in `_build/redflag.py`.

## No email addresses in the sheets

This repo is public, its history too. Take the email column out before a `talks.csv` goes up. Turn the check on once per clone:

```
git config core.hooksPath .githooks
```

From then on `git push` stops when a `_db/*.csv` in it holds a contact column, an email address or a phone number
(`_build/check_sheets.py`). It does not see files uploaded on github.com; those are only cleaned after they land.

## Home-page Sponsor and Partner strips

Two rows of logos cross the whole window (`home/_templates/_logo_run.html`), the same ones on SREday, LLMday and PLATFORMday.
`partners.yaml` at the repo root decides who runs where; the file is the same in the three repos:

- **Sponsor strip**: drop the logo file into `sponsors/`, it runs there by itself.
- **Partner strip, for a host or local partner that is not a tech company** (a tech company runs in the Sponsor strip, also when it mostly hosts): logo into `sponsors/` AND its file name into
  `front_page_partners`. Only the front page reads that list; at their own event nothing changes.
- **Partner everywhere** (community, media, sister conference, job board): logo into `sponsors/` AND its file name into the
  right one of the other lists.
- **Duplicates**: other files of a company's logo go under `hidden_duplicates`, so it runs only once.

While a front page is built it takes the logos it lacks from the other two sites (`_build/shared_logos.py` reads their
`sponsors/list.json`), so a new logo is on all three after the next nightly build. A new version of a logo, a logo that has
to go and every change to `partners.yaml` go into all three repos.

A logo file is a 400x400 square with the logo in the middle and nothing (transparent) around it.

## Community heroes on /status/

**Parked since December 25 2026** (`communityhero_parked: true` in home/metadata.yml). Set it to false to bring back the tab and the pages.

The Heroes tab tracks two measurable things per hero, for hero tickets requested since 1 Sep 2026 (when the form flow started; the ticket type is older):

- **Ticket (Luma):** a guest holding a "Community Hero" ticket. Pending/waitlist = *Ticket requested*, approved = *Ticket granted*.
- **Form:** Luma's "registration pending" email links to `/<event>/communityhero/`, so the hero *received the form* the
  moment the ticket was requested; a report from that page (the "Community hero" Apps Script sheet) = *All completed!*
- **Sleeping Hero - needs attention:** 24 h after receiving the form, no report, ticket not declined, event still ahead.
  Sleeping Heroes sit on top, then heroes inside their 24 h, then completed forms by submission time (newest first).

The page shows a name linked to LinkedIn and nothing else personal (no email, company, answers or proof). Stages are
recomputed from the viewer's clock. Needs `LUMA_API_KEYS` and `COMMUNITYHERO_FEED` in the build (both Actions secrets).

## Sponsor lead form

The home page `#sponsor` section has an "Email us" expandable form under the Calendly widget
(`home/_templates/index.html`). It posts JSON to a Google Apps Script web app whose source lives in
`_build/lead-form.gs`; the script emails `hello@llmday.com` **and** the sponsor in one message
(from `mark@llmday.com`) so the thread is open for both sides immediately.

- The deployed `/exec` URL lives in `home/metadata.yml` -> `lead_form_url`. When it is empty the form
  falls back to a prefilled `mailto:` link, so the UI can ship before the script is deployed.
- Deploy / re-deploy steps are in the header comment of `_build/lead-form.gs` (Web app, Execute as: Me,
  Who has access: Anyone). Editing the script needs a new deployment *version*; the URL stays the same.
- Same deployment can serve sreday/platformday: the form sends `brand`, the script maps it to inbox + alias.
  PEC (promptengineering.rocks) shares all five deployments too (brand key `pec`, sends from `mark@llmday.com`
  because it has no alias of its own; speaker code PEC20).
- "Schedule a call" (`_meeting.html`, 2026-12-27: every sponsor form - front page, /sponsor/, /host/, event and talk pages, Conf42) books
  the call on scan.sreday.com (badger repo, `snoop/book.go`). Same file everywhere; the master is sreday's
  `home/_templates/_meeting.html`: edit it there and copy it to every `_templates/` that has one.
- The email lists `Form sent from: <page URL>` (home page -> `https://llmday.com/`, event page -> its folder URL).
- Event pages (event index + talk pages) use the same form as the "Become A Sponsor" pill via
  `_event_template/_templates/_lead_form.html` (propagated into every `20*/_templates/`); the event build
  reads `lead_form_url` from `home/metadata.yml`. That partial is a deliberate COPY of the home-page block in
  `home/_templates/index.html` (label, pill colour, card border and navbar hash differ) - when changing fields
  or copy, edit both, then propagate the partial to all event folders.

## Hero pills: CFP or Register

Every event page hero shows CFP/Register on the left, the social pill in the middle and Sponsor on the right
(`_event_template/_templates/_base.html`, propagated to every `20*/_templates/`). The left pill is decided at build time:
`cfp_is_open()` in `_event_template/_build/generate.py` asks `https://cfp.ninja/api/v0/e/<slug>` (slug taken from the
event's `cfp_url`) and applies cfp.ninja's own rule - the CFP is open only while `cfp_status` is `open` AND `cfp_close_at`
is in the future. Closed, reviewing or complete, or a passed close date, turns the pill into **Register** linking to
`#tickets`. Anything uncertain (no cfp.ninja URL, network error, unknown slug, CFP not open yet) keeps **CFP**; past
events are not probed. `SKIP_CFP_CHECK=1` skips the request for offline builds. Because it is build-time, a CFP that
closes on cfp.ninja shows as Register after the next push to `main`.

## Speaker onboarding (hidden page)

Every non-frozen event gets a hidden page at `/<event>/onboarding/` (e.g. `/2026-london-q3/onboarding/`) with
a passphrase-gated form: paste one or many speaker emails, **Preview**, **Send now** or **Send in 1 hour** (the latter leaves a Gmail draft that a timed trigger sends; edit the draft meanwhile, delete it to cancel). A Google Apps Script then emails
the ONE universal "`<Event> - <Month Day> - Info for speakers`" message From `mark@llmday.com` To that same alias (hello@ is not copied)
with every speaker in **Bcc**, and files the thread in the Inbox unread under the "Speaker onboarding" label
(speaker "OK" replies land on it).

- Template: `_event_template/_templates/onboarding.html` (standalone, does not extend `_base.html`, `noindex`,
  never listed in the sitemap; identical in all three repos - the colour comes from `brand_color`). Propagated to
  every `20*/_templates/` like the other templates.
- Facts: `_event_template/_build/generate.py` builds `onboarding_event` from `metadata.yml` (`date_string`,
  `city_name`, `attendees`, `base_path`, `youtube_url`, `calendly_sponsor_url`) plus the venue name/address
  scraped from `_templates/venue.html` (first `<h4>` and the `<p>` after it, up to the first blank line).
  The event name is `brand + city + year + quarter` from the folder name. Optional per-event overrides in
  `metadata.yml`:
  ```yaml
  onboarding:
    event_name: "SREday London 2026 Q3"      # default: built from the folder name
    venue_name: "Everyman Canary Wharf"      # default: scraped from venue.html
    venue_address: "Crossrail Place, ..."    # default: scraped from venue.html
    slot_minutes: 25                         # default 30 (talk = slot - 5)
    dinner: "TBC"                            # "TBC" | free text | "none" (drops the dinner line)
    extra: ""                                # optional paragraph before "What happens next?"
  ```
- Email wording lives ONLY in the Apps Script `_build/onboarding-form.gs` (kept in the llmday repo; one
  deployment serves all brands). Deploy steps are in its header comment. The `/exec` URL goes into
  `home/metadata.yml` -> `onboarding_form_url` in all three repos; while it is empty the page refuses to send.
- Protection: passphrase in the Script Property `ONBOARDING_PASSPHRASE` (never in the repos); 3 wrong attempts
  lock the endpoint for 15 min, 10 for 24 h (delete the `ONBOARDING_LOCK` property to clear); daily caps of
  50 sends / 500 recipients; max 50 recipients per send. Sender, template and links are pinned server-side.

## Speaker fast track (hidden page)

Every non-frozen event also gets `/<event>/fasttrack/`: an invite-only submission form for speakers we already
talked to (the bypass of the public cfp.ninja CFP). Fields: who they talked to on our team, name, company,
email, LinkedIn, talk title, abstract (markdown), short bio (markdown), headshot (required since 2026-12-14, co-speaker too).
The headshot is uploaded untouched and arrives attached as **`<Name>.<original extension>`** (10 MB max); everything is
posted as JSON to `fasttrack_form_url`.

- Template `_event_template/_templates/fasttrack.html` (standalone, noindex, not in the sitemap, identical in all
  three repos); facts come from `fasttrack_event` built in `_event_template/_build/generate.py` (subset of the
  onboarding facts). Backend `_build/fasttrack-form.gs` (kept in the llmday repo, its own Apps Script
  deployment "Fast track"); URL in `home/metadata.yml` -> `fasttrack_form_url`.
- The email is organizer-facing: From `mark@<brand>` To that alias, Reply-To the speaker (who is NOT copied), Cc only
  the outreach route when the team member is recognised: Miko/Mark/Aleksandra -> `aleksandra@sreday.com`, Anna/Blanka/Sylwia -> `anna@<brand>`,
  Petras/Magdalena/Emilia -> nobody extra. Unrecognised names add no Cc. The alias table (nicknames, typos via
  edit distance) lives in the `.gs`; the page fetches it for the live hint. Body format mirrors Anna's outreach
  mails: red heading, invited-by line with the form URL, then a Name/Email/Organization/LinkedIn/Talk Title/Talk Abstract/Bio table. Subject `<Name> - Fast Track - <Event>`. Headshot optional.
- Guards: honeypot, 30 submissions/day, 5 MB per attachment, LinkedIn host check, links pinned to the brand domain.

## Hello deck (hidden page)

Every event gets `/<event>/hello/`: the opening slides for the venue screen (after the PLATFORMday Austin 2026 deck).
Open it on the presenting laptop, press **Fullscreen** (or `F`), then use a clicker, the arrow keys, PageUp/PageDown or a click.

Slides: Hello <city> (logo, the site's 404 mascot, QR to the event page, WhatsApp + LinkedIn QRs, the city panorama, the
site's Montserrat/Roboto), Meet our team, Share the love, Sponsors & partners (`sponsors:` in metadata.yml, in that order,
a pill sized to its logos), Other brands (Conf42 last), Open source (cfp.ninja, Reliaburger), each sister brand's upcoming
events on a dotted world map in its own colours (not PEC: `tour: false`), then this brand's own roadmap
(with its mascot sticker), and last its QR code with the splash cards (`photo_url`) of its next 3-5 events.

- Built by `_event_template/_build/hello.py` + `_templates/hello.html` (identical in sreday, llmday, platformday, PEC).
  The QR codes are inline SVG made at build time; nothing per event to type.
- `hello-deck/` at the repo root (identical in the four repos): `hello.yaml` (team, WhatsApp link, brands with logo,
  mascot, colours and site), team photos and brand images. Change it in all four repos.
- The sister brands' events come from their published `metadata.yml` (cached 30 min in `.cache/hello-sisters.json`;
  `SKIP_HELLO_FETCH=1` or `SKIP_CFP_CHECK=1` builds offline from the cache). An event only shows once its date is today or later.
- Tentative events (planned, not on the sites yet) are `tentative:` entries per brand in `hello.yaml` (city + month): grey
  dots with the month only, dropped once a published event has the same city and month. The map (`hello-deck/brands/world-dots.png`, drawn by
  `hello-deck/tools/make_world_dots.py`) places each city from `cities:` in `hello.yaml` - a new city needs its coordinates
  there (the build warns). One pin per city with all its dates; arcs in date order; "Many more to be announced soon!" below.
- noindex, not in the sitemap; a failure prints `WARN hello` and never stops the build.

### Live schedule

Every event gets `/<event>/live/`: the schedule as it happens, for a screen at the venue (Marek 2026-11-02).
- What's on now in every room (a keynote alone gets the whole screen), a progress bar with the minutes left, what's
  next per room, a shared break as one big card, the next break and the wrap-up in the footer. Before the day: a
  countdown and the first five items; after: "That's a wrap". Full-screen button (or the F key).
- Built by `_event_template/_build/live.py` + `_templates/live.html` (identical in sreday, llmday, platformday, PEC)
  from the same `talks_by_tracks` as the Schedule, so it always matches it; multi-day events get each day's date.
- Runs on the viewer's clock (absolute times, any laptop time zone) and re-reads itself every 5 minutes, so a deployed
  schedule change shows up without a reload. `?at=10:40` (or `?at=2026-11-02T10:40`) runs it from that event time,
  for trying it out.
- noindex, not in the sitemap, not built for past/ events; a failure prints `WARN live` and never stops the build.
