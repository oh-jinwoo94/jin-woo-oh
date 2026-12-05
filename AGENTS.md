# jin-woo-oh.com

Static academic website, served by GitHub Pages from `main` (custom domain in `CNAME`). If `AGENTS.local.md` exists (gitignored), read it before starting: it holds the owner's preferences and private notes. Never copy its contents into tracked files.

## Rules

- Never invent facts (titles, awards, roles, numbers). If something isn't in the repo or a source the owner points to, ask.
- Show drafts of new or rewritten text before committing.
- Commits: one short line (e.g. `Add ENCODE preprint to CV`), no trailer.
- **Never push.** Pushing to `main` deploys the site live, and only the owner pushes. Commit locally and stop there.
- Don't remove the discoverability pieces (`ko.html`, hreflang tags, JSON-LD, `llms.txt`, `sitemap.xml`, `robots.txt`, verification meta tags) without asking.

## Layout

```
index.html  cv.html               the English pages, served at / and /cv
ko.html                            GENERATED Korean homepage (/ko); never edit by hand
i18n/ko.html                       the Korean text for /ko (each translated block, plus title and description)
llms.txt  sitemap.xml  robots.txt  CNAME  _config.yml
assets/css/site.css                prebuilt Tailwind (never hand-edit; scripts/build-css.sh)
assets/css/theme.css               shared theme for all pages
assets/img/  assets/video/  assets/data/
scripts/check.py                   site checks; run before every commit
scripts/set-date.py                set every "last updated" date at once
scripts/build-css.sh               rebuild site.css after changing Tailwind classes
scripts/build-ko.py                rebuild ko.html from index.html + i18n/ko.html
.github/workflows/check.yml        runs check.py on every push
```

- `index.html`: hero, career arc, About, research highlight cards (open a modal), selected publications. Its inline `<style>` holds only homepage-only styles (animations, modals, simulation slider).
- `cv.html`: full CV.
- `/ko` is the homepage with the degree line, tagline, About, the research-highlight card titles (no descriptions) and the Publications heading/button in Korean (plus a Korean title and description for search). Everything else, including the card pop-ups, stays English by decision. Ambiguous technical terms stay in English inside Korean text. `scripts/build-ko.py` copies `index.html` and swaps in the `<template>` blocks from `i18n/ko.html` at the `<!-- i18n:… -->` markers. The `EN | 한국어` switch in the nav moves between `/` and `/ko`.
- `llms.txt`: plain-text profile for LLMs and crawlers; mirrors the CV.
- `_config.yml` keeps `AGENTS.md`, `README.md`, `scripts/` and `i18n/` off the live site. Add any new non-page file there.
- New pages go in the root (`name.html` is served at `/name`). New images go in `assets/img/`.

## Before every commit

1. `python3 scripts/set-date.py` if content changed (updates JSON-LD, footers, `llms.txt`, `sitemap.xml`).
2. `python3 scripts/build-ko.py` after any change to `index.html` or `i18n/ko.html`.
3. `scripts/build-css.sh` if you added or changed Tailwind classes.
4. `python3 scripts/check.py` must pass: broken links, stale assets, date drift, sitemap/canonical/hreflang mistakes, missing verification tags, a stale `ko.html`, and terms from `.private-terms` (gitignored) on public files.
5. Preview: `python3 -m http.server`, then open `http://localhost:8000`.

## Keeping pages in step

- **New publication:** `cv.html` (Full Publications, under the right affiliation, newest first). If major, also `index.html` Selected Publications and `llms.txt`.
- **New role or affiliation:** `cv.html` Experience, `index.html` hero, career arc and About, `i18n/ko.html` (Korean About, description), JSON-LD (`jobTitle`, `worksFor`, `description`), page titles and meta descriptions, `llms.txt`.
- **Homepage tagline, About or research card text changed:** update the Korean version in `i18n/ko.html` to match (natural Korean, not a literal translation).
- **Award, talk, service:** `cv.html`; awards also in `llms.txt`.
- **New page:** root `name.html`, both stylesheets linked, canonical `https://jin-woo-oh.com/name`, entry in `sitemap.xml`, nav link.
- After every edit: `python3 scripts/build-ko.py`, then `python3 scripts/check.py`.

## Conventions

- Job title: "Independent Research (IR) Fellow" in Experience entries; "Independent Research Fellow" in heroes, page titles and JSON-LD.
- Own name in author lists: `<span class="self-name">Jin Woo Oh</span>`, with `*` inside the span only for true co-first authorship.
- `*` = co-first authors with equal contribution; `••` = highlighted "of outstanding interest" in *Curr. Opin. Genet. Dev.* Both are defined in the Publications legend; use them for nothing else.
- After each publication, an italic role note: `<br><em class="text-slate-500 text-xs">…</em>`.
- Consortium papers (ENCODE, IGVF) where the owner is on the roster, not the byline: the consortium is the author, no `self-name` span, never a `*` (even if a roster footnote says "equal contributions"). Role note: `Contributing member, <center or group>`. Copy an existing entry.
- Preprints: DOI link plus "· Under review".
- Unpublished work only in general terms: no titles, collaborators or data that aren't public.
- Korean meta description: 80 characters or fewer (Naver's limit).
- Shared look lives in `assets/css/theme.css`, not page `<style>` blocks. The homepage modals deliberately stay dark.
