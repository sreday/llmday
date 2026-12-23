# Events: upcoming and running ones at the top, finished ones in past/ (make archive moves them, Marek 2026-10-17).
# Every event's own build reads the repo root through ../ (home/metadata.yml, about.yaml, sponsors, sibling events...),
# so all events and home are built side by side in .build/ - hard links of their folders (no extra disk) plus links to
# the shared root items. Nothing inside an event folder depends on where it lives, a past event keeps every feature
# (edit it in past/, it is rebuilt on every deploy) and the URLs never change: the output still goes to static/<event>/
# REUSE (2026-12-03): finished events whose inputs did not change are not built - the deploy keeps their live folder
# (_build/fingerprint.py; empty unless the workflow sets it). They are still staged: other events read their data.
events := $(filter-out $(REUSE),$(wildcard 20*) $(notdir $(wildcard past/20*)))

# every event from 2027 on has a thumbnail "on stage" (link previews, /<event>/teasers/; Marek 2026-12-23): one that is missing or shows an old day is made here. It never stops the build.
# The same for the two layers of a front page card, whose city slides under the mouse (split_cards.py)
generate:
	-@python3 _assets/stage-cards/make_cards.py --missing
	-@python3 _assets/event-cards/split_cards.py --missing
	@$(MAKE) --no-print-directory stage
	@$(MAKE) --no-print-directory site
	python3 _build/index404.py   # the 404 page's lists of each event's pages, now that every event is built
	# Serve the files as they are: no Jekyll pass on GitHub Pages (it took ~4 min per deploy)
	touch static/.nojekyll

# Home first (2026-12-13): under make -j it starts as soon as the events it reads are built and runs beside the others,
# instead of alone at the end (~20 s on SREday). The other finished events go through their own make (same job
# slots): queued in this one, they took every slot ahead of home. index404.py fills in the 404 page's lists once
# everything is built.
# Home reads the built pages of the upcoming events, of the events its metadata.yml lists (the /status/ hours) and of
# redirect targets (one stub per page of a renamed event): it waits for those, also when one is finished (or kept
# from the live site: then built here for home only). Those finished ones are built in this make, never in both.
upcoming := $(filter-out $(REUSE),$(wildcard 20*))
finished := $(filter-out $(REUSE),$(notdir $(wildcard past/20*)))
home_reads := $(shell python3 -c "import yaml; m = yaml.safe_load(open('home/metadata.yml', encoding='utf-8')) or {}; print(' '.join(sorted({str(e.get('url') or '').strip('./').rstrip('/') for e in (m.get('events') or []) if isinstance(e, dict)} | {str(r.get('to') or '').strip('/') for r in (m.get('redirects') or []) if isinstance(r, dict)})))" 2>/dev/null)
home_reads := $(filter $(notdir $(wildcard 20* past/20*)),$(home_reads))
static/index.html: $(addprefix .build/,$(addsuffix /static/index.html,$(home_reads)))

site: static/index.html $(addprefix static/,$(addsuffix /index.html,$(upcoming) $(filter $(home_reads),$(finished)))) finished-events

finished-events:
	+@$(if $(filter-out $(home_reads),$(finished)),$(MAKE) --no-print-directory $(addprefix static/,$(addsuffix /index.html,$(filter-out $(home_reads),$(finished)))),true)

# .build/ = every event folder (top and past/) and home, hard-linked, their static/ left out; everything else at the
# root linked in as it is. sponsors/ is hard-linked too: event Makefiles run "cp -r ../sponsors static", which would
# copy a link as a link. Each one's static/ is made here, before anything builds: under make -j an event's "deps"
# (mkdir static) and "theme" (cp ../_assets/template_v1/* static/) run side by side, and when the cp won it copied
# assets/ AS static/ - no assets/css, a page without styles (Hamburg, 2026-11-17). An event both at the top and in past/ stops the build: an upload landed in the old folder.
stage:
	@for d in past/20*; do \
		[ -d "$$d" ] || continue; \
		if [ -d "$${d#past/}" ]; then echo "$${d#past/} is both at the top and in past/ - move its new files into $$d"; exit 1; fi; \
	done
	@mkdir -p .build static .cache
	@for d in 20* past/20* home sponsors; do \
		[ -d "$$d" ] || continue; \
		rsync -a --delete --exclude /static/ --link-dest="$(CURDIR)/$$d/" "$$d/" ".build/$$(basename $$d)/"; \
		mkdir -p ".build/$$(basename $$d)/static"; \
	done
	@for e in .build/20*; do \
		[ -d "$$e" ] || continue; \
		n=$$(basename $$e); [ -d "$$n" ] || [ -d "past/$$n" ] || rm -rf "$$e"; \
	done
	@for f in $$(ls -A); do \
		case "$$f" in 20*|past|home|sponsors|static|.build) continue;; esac; \
		ln -sfn "../$$f" ".build/$$f"; \
	done
	@ls past 2>/dev/null | grep '^20' > .build/.past-events || true

.build/20%/static/index.html: .build/20%/_build/* .build/20%/_templates/* .build/20%/_db/* .build/20%/Makefile .build/20%/metadata.*
	@echo $@
	cd .build/20$* && \
		make clean && \
		make generate

static/20%/index.html: .build/20%/static/index.html
	@echo ">>>" $@
	cp -r .build/20$*/static/ static/20$*
	cp .build/20$*/metadata.yml static/20$*
	python3 _build/scrub_csv.py .build/20$*/_db/talks.csv static/20$*/talks.csv   # never the raw sheet export: no emails or phones on the site
	python3 _build/transcripts.py .build/20$*/_db/transcripts static/20$*   # talk transcripts folded under the video, closed: read by search engines and AI (2026-12-12)

# Home (and its /status/ page) reads the upcoming events' built pages (the schedule's start / end hours), so with make -j
# it must wait for them; without this it raced them and saw no page = "no schedule yet" (PLATFORMday, 2026-10-22).
static/index.html: .build/home/**/* $(addprefix .build/,$(addsuffix /static/index.html,$(wildcard 20*)))
	cd .build/home && \
		make clean && \
		make generate && \
		cp -r static/* ../../static && \
		cp metadata.yml ../../static
	cp -r photos ./static
	cp -r speakers ./static
	cp -r ambassadors ./static
	cp -r sponsors ./static

# finished top-level events -> past/ (git mv); DRY=1 only lists them
archive:
	python3 _build/archive_events.py $(if $(DRY),--dry-run)

env:
	python3 -m venv env

deps:
	pip install -r _build/requirements.txt
	mkdir -p static

clean:
	rm -rf ./static/* ./20*/static/* ./past/20*/static/* ./.build/*/static/*

serve:
	python3 _build/serve.py
	open http://localhost:8080

optimize:
	python _build/optimize_images.py

.PHONY: env deps clean serve optimize stage site archive finished-events
