# LLMday — project overview for Claude Code

## What this is
A static site generator for the LLMday conference series. Each event is a separate folder (e.g. `2026-warsaw-q1/`). Python + Jinja2 renders HTML into a `static/` subfolder per event.

## How to build

Build one event:
```bash
cd 2026-warsaw-q1
make generate
```

Build all events:
```bash
for d in 2026-*/; do (cd "$d" && make generate); done
```

Output lands in `<event>/static/` — that's the deployable folder.

## Folder structure

```
_event_template/        ← master template — changes here propagate to all events
  _build/generate.py    ← the build script
  _templates/           ← Jinja2 HTML templates

_assets/template_v1/    ← shared CSS, JS, images (copied into static/ at build time)
  assets/images/        ← shared images, including llama-gif.gif

sponsors/               ← sponsor logo images (copied into static/ at build time)
sponsorship.yaml        ← pricing tiers definition
home/metadata.yml       ← single source of truth for all events list

2026-warsaw-q1/         ← one event folder (all event folders have identical structure)
  _build/generate.py    ← copy of _event_template/_build/generate.py
  _templates/           ← copy of _event_template/_templates/
  _db/talks.csv         ← speaker/talk data for this event
  _db/sponsors.csv      ← sponsor data for this event (if present)
  metadata.yml          ← event-specific config (city, date, capacity, etc.)
  assets/               ← event-specific images
  static/               ← BUILD OUTPUT (git-ignored)
```

## The golden rule
**Always edit `_event_template/` first, then copy to all event folders.**

After changing `_event_template/_build/generate.py` or any file in `_event_template/_templates/`, propagate with:
```bash
for event in 2025-* 2026-* 2027-*; do   # never the frozen 2022-2024 folders (sreday only has those)
  cp _event_template/_build/generate.py $event/_build/generate.py
  cp _event_template/_templates/_base.html $event/_templates/_base.html
  cp _event_template/_templates/sponsorship.html $event/_templates/sponsorship.html
  cp _event_template/_templates/onboarding.html $event/_templates/onboarding.html
  cp _event_template/_templates/fasttrack.html $event/_templates/fasttrack.html
  cp _event_template/_templates/invitation.html $event/_templates/invitation.html
  cp _event_template/_templates/onboardsponsor.html $event/_templates/onboardsponsor.html
done
```

## talks.csv status
`talk` / `keynote` / `workshop` are on the site (keynote = plenary + pill, workshop = pill), `draft` is left out of the build
but counted separately on /status/; legacy `confirmed` = talk and a `Keynote:` title prefix still works. Table in README.md.
Classifier: `talk_kind()` in `_event_template/_build/generate.py` (mirrored in home/_build/generate.py and _build/redflag.py).

## Key templates
- `_templates/sponsorship.html` — sponsorship page; pricing tiers + expandable stats panel
- `_templates/index.html` — event homepage
- `_templates/_base.html` — shared layout; its og:image/twitter:image use the event's thumbnail "on stage" (`home/assets/stage/cards/`, every event has one since 2026-12-24; from 2027 on they are made by themselves before the build: `_assets/stage-cards/make_cards.py`), else its `photo_url` card image from `home/metadata.yml` (computed as `og_image_url` in generate.py, falling back to the first hero photo with a build warning); a talk page uses its YouTube thumbnail (`teasers/<Speaker>.png`) plus its own og_title/og_description. In CI `_build/og_images.py` then turns every page's picture into a <250 KB 1200 px JPEG at `/og/<hash>.jpg` and writes the full og/twitter tag set right after `<title>` (fallbacks: event picture, home picture; redirect stubs copy their target)

## Stats panel (sp-stats-inner)
The "I need more stats" expandable section on the sponsorship page has two kinds of content:
- **Dynamic** (from generate.py): total_attendees, total_speakers, total_events, total_countries, global_top_companies (top 10 speaker orgs across all events), global_sponsors (deduplicated sponsors), timeline_events
- **Static** (hardcoded, derived from attendee CSV analysis): role breakdown, seniority, company size, top attendee companies

**Job-title filter:** `looks_like_job_title()` / `company_parts()` near the top of `_build/generate.py` keep speakers' job titles ("Principal Software Engineer", "Team Lead, SRE", "ex-Google SRE", stealth/independent/freelance) out of both the About panel's "Companies presenting" list and the sponsorship top-companies stats. A value is a title when its last word is a role noun, it carries seniority + a role word, starts with `ex-`, or consists only of role/tech vocabulary; company names with a proper noun survive ("Varnish Software", "Reliability Engineering Lab"). Dropped values are printed at build time. To extend, add words to `_JT_ROLE_NOUNS` / `_JT_VOCAB` / `_JT_EXPLICIT` in `_event_template/_build/generate.py` and propagate. Same code in sreday, platformday and PEC.

## Sister repos
Same structure: `sreday`. Changes to shared templates/logic often need to be applied to both.

## Dependencies
```bash
pip install jinja2 markdown pyyaml --break-system-packages
```
If `jinja-markdown` fails to install (network proxy), a local stub exists at `_build/jinja_markdown.py` — copy it alongside `generate.py` before running the build.

## Twin events: LLMday London = PEC London (Marek 2026-11-27, "until further notice")
An event whose `metadata.yml` says `twin: pec` (today `2026-london-q4`) is ONE event under two brands: one lineup, schedule, sponsors, Luma (`luma_evt`) and CFP (`cfp_url`, this repo's cfp.ninja event), one tab in LLMday WWW. **Everything about it is changed here, in llmday.** promptengineering.rocks copies this folder every 15 minutes (PEC `twins.yml`, `_build/twin_sync.py`, workflow `twin.yml`), keeping only PEC's brand (`_build/twin.yml` there): an edit made on the PEC side is put back. Headshots reach PEC on the PEC circle automatically. Deck dump: this repo ships and reminds for both brands' uploads (`upload_brands()` in `_build/deckdump_pull.py`). PEC is not a cfp.ninja sync source, so the shared CFP never flip-flops. New twin: "announce LLMday London for <date>, with PEC as its subsidiary" (skill announce-twin).
