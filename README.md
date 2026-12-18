# ave-x blog — the paper-and-ink redesign

A rebuild of [ave-x.github.io](https://ave-x.github.io) — same words, new clothes:
a printed journal instead of a dark dashboard. Cream stock, ink, one monospace
face (Adwaita Mono) for everything, small-caps labels, hairline rules, one
vermilion accent, and a night setting that keeps the same grid.

Everything the live site said is still here — every research entry, post,
cheatsheet, tag page, the record rail, the colophon, the 404 copy. Nothing was
removed; the content was lifted straight off the live pages (18 Dec 2026) and
checked word-for-word against them.

```
python3 build.py            # bake content/ into site/
python3 build.py --serve    # bake, then serve http://127.0.0.1:8123
```

Python 3.9+ and nothing else. No framework, no template engine, no node_modules,
no network at build time, and none at run time either: the page loads no
webfont, no analytics, no third-party request of any kind.

## What is where

```
content/
  site.json       name, handle, wordmark, description, url, email, links, timezone
  home.json       hero (kicker, name, lede, where), the record rail, the colophon
  research.json   the ten entries (meta, title, summary, the problem/build/taught
                  parts, tags, link) plus the repositories ledger
  posts.json      the four analysis posts: date, dek, read time, tags, body
  writeups.json   the three cheatsheets: area, updated date, read time, tags, body
  pages.json      about (prose, facts, updated), contact, others, tags, 404 copy
  tags.json       the four shelves: offense / defense / field / other and their tags
static/
  assets/site.css      tokens, type, every component, print stylesheet
  assets/site.js       clock, theme switch, progress rule, toc marker, tag filter
  assets/              icons, logo, og card
tools/
  og.html              source for the social card (screenshot it at 1200×630)
build.py                the whole build; writes site/ and checks every link
site/                   output — deploy this
```

`content/*.json` holds the words and nothing else. Bodies (`posts.json`,
`writeups.json`, `research.json`, `about.body`) are HTML fragments: `p`, `h2`–`h4`,
`ul`, `ol`, `pre[data-lang]`, `table`, `code`, `strong`, `em`, `a`. The build does
not interpret markdown — what is in the JSON is what gets rendered.

## Writing

**A post** — append to `content/posts.json`:

```json
{
  "slug": "your-slug",
  "title": "Your title",
  "date": "2026-12-01",
  "dateText": "1 dec 2026",
  "readText": "4 min read",
  "dek": "One sentence that appears under the title and in the RSS description.",
  "tags": ["detection", "web"],
  "body": "<p>Opening paragraph.</p>\n<h2 id=\"a-section\">A section</h2>\n<p>…</p>"
}
```

Give every heading an `id`: the on-this-page rail is generated from the `<h2 id>`
elements in the body, and the link checker fails if a fragment points at nothing.

**A cheatsheet** — append to `content/writeups.json`'s `items`:

```json
{
  "slug": "your-sheet",
  "area": "Detection",
  "title": "Your checklist",
  "dek": "One sentence.",
  "updatedText": "1 dec 2026",
  "date": "2026-12-01",
  "readText": "2 min",
  "tags": ["detection", "logging"],
  "body": "<p>…</p>"
}
```

The `area` sets the little colour square: `Detection` → defense, `AI` → offense,
`Field` → field, anything else → other.

**A research entry** — append to `content/research.json`'s `items`. The body is
split into labelled parts, which render as the two-column ruled blocks:

```json
{
  "slug": "your-tool",
  "meta": "tooling · 2026",
  "title": "your-tool",
  "summary": "One sentence for the index and tag pages.",
  "parts": [
    { "label": "The problem", "html": "<p>…</p>" },
    { "label": "The build", "html": "<p>…</p>" },
    { "label": "What it taught me", "html": "<p>…</p>" }
  ],
  "tags": ["tooling", "detection"],
  "link": { "href": "https://github.com/ave-x/your-tool", "label": "repository" }
}
```

`link` may be `null`. The repository ledger is the `repos` array in the same file.

**A tag** — add it under the right shelf in `content/tags.json`:

```json
{ "key": "sigma", "label": "Sigma" }
```

Counts, tag pages and the tag index are all derived — never edit them by hand.

## Deploying to GitHub Pages

**Option A — Actions.** Push this folder to `github.com/ave-x/ave-x.github.io`
and set *Settings → Pages → Source: GitHub Actions*. `.github/workflows/pages.yml`
runs `python3 build.py` on every push to `main` and publishes `site/`.

**Option B — manual.** `python3 build.py`, then commit the contents of `site/` to
the root of the Pages repository. `site/.nojekyll` is generated so the files are
served as-is.

Custom domain: drop `CNAME` into `static/` (it is copied through) and change
`url` in `content/site.json` so canonical links, RSS and the sitemap follow.

## Design notes

- **Surface.** Home opens with the summary — kicker, a bold statement sentence,
  the supporting line, the where line — then the record as a five-column spec
  strip and the contents index; the name is not up top at all, it signs the
  page in the colophon. No clock on the home page. /research/ is a catalogue with a two-column index;
  /analysis/ and /ctf-writeups/ are editorial lists; entries are reading pages
  with the table of contents in the right-hand margin. No card grids, no pills,
  no glass, no glow.
- **Type.** One monospace family for everything — `Adwaita Mono` (the GNOME
  system face) with `DejaVu Sans Mono` → `Liberation Mono` → `ui-monospace` →
  `SF Mono` → `Menlo` → `Consolas` → `monospace` behind it, so on Linux it is
  Adwaita Mono and on macOS/Windows it degrades to the system monospace. No
  webfont is fetched: a security blog that phones Google Fonts for its
  letterforms is a bad look.
  - two weights only, 400 and 700, because Adwaita Mono ships exactly those
    (never ask a font for 500/600 unless it has them — the browser fakes it)
  - hierarchy comes from size, weight, case, colour and rules, not families:
    bold tight-tracked display, regular body, 9–10px uppercase labels at 0.08em
  - body measure is 37rem (~64 characters of monospace); articles 0.95rem/1.68
  - headings get `text-wrap: balance`, body copy `text-wrap: pretty`
- **Mark.** `static/assets/logo-knight.png` (96 px) is the masthead mark and the source of every
  icon: `favicon.svg` (the same PNG embedded as a data URI), `favicon-32.png`,
  `apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png` for the webmanifest. Replace that
  one file and regenerate the sizes to change the tab icon.
- **Icons.** Drawn by hand as inline SVG in `build.py` (`ICONS`), one 24-unit
  grid, one 1.6 stroke, `currentColor`: the colophon's GitHub / LinkedIn /
  Hack The Box / HackerOne / Bugcrowd / Email links are icon links (label kept
  as `title` + screen-reader text), and the masthead theme switch is a
  moon/sun that swaps with `[data-theme="night"]`. No icon font, no sprite
  request, no third-party anything — eight icons, zero bytes over the wire
  beyond the HTML.
- **Palette.** One paper, one ink, one vermilion accent. Three shelf colours
  (vermilion = offense, petrol = defense, ochre = field, graphite = other) used
  only on the 5px tag squares and the tag-group marks — that is the site claiming
  its purple-team stance in colour, not decoration.
- **Two settings.** Paper (default) and night, on the same grid, switched by the
  masthead toggle, remembered in `localStorage`, and applied before first paint
  by a two-line inline script so there is no flash. `prefers-reduced-motion` is
  respected; `scroll-behavior: smooth` is turned off under it.
- **Motion.** Underline and colour transitions at 160–200ms, a 2px reading
  progress rule on entry pages, an active marker in the margin toc. Nothing
  fades in, nothing bounces.
- **Print.** Hand-written print stylesheet: paper goes white, plates, rules,
  rails, progress and nav drop out, tables and code blocks keep their boxes,
  external links print their URL, blocks avoid page breaks.
- **Accessibility.** Skip link, real landmarks, `aria-current` on nav and toc,
  44px-ish targets, visible `:focus-visible` outlines, `[hidden]` honoured,
  contrast checked for both settings (ink ≈ 14:1, muted ≈ 4.9:1 on paper).
- **No JavaScript?** Everything still works: the clock shows the timezone name,
  the filters simply do nothing, the theme is paper. All content is in the HTML.

## Where the content came from

The authoritative content was the live site, which had moved on from the
`ave-x-portfolio` working copy on disk (research / analysis / ctf-writeups, ten
projects, 17 tags). Each live page was fetched, its text and body HTML extracted
into `content/*.json`, and the new site's text compared back against the live
text word for word: every live word is present in the new output. The single
difference is deliberate — the live home page printed the local-time readout
twice (hero and record rail); the redesign prints it once.

Nothing else was added or reworded. The totals on the home index (`17 entries`,
`10 entries`, `4 posts`, `3 notes`), the `01 — 10` ranges, the tag counts, the
read times, the previous/next pager and the "N entries filed under this tag."
line are derived from the content at build time.

## Licence

Code (build script, CSS, JS, markup) — MIT. Writing and images — all rights
reserved.
