# ave-x.github.io

Personal site of Abdelrahman Khaled — purple team security engineer.
Attack, detect, explain.

Hand-built: markdown in, static HTML out, one Python file, zero dependencies.
No framework, no analytics, no cookies, no build service.

```
python3 build.py            # bake into site/
python3 build.py --serve    # bake, then serve on http://127.0.0.1:8123
```

Requires Python 3.9+ and nothing else. `build.py` checks every internal link
before it exits, so a broken href fails the build with a nonzero status.

## What is where

```
content/
  posts/*.md        one markdown file per post (front matter + body)
  cheatsheets/*.md  desk references, same front matter plus an `area`
  pages/about.md    long-form page copy
  work.json         projects shown on /projects/ and the home page
theme/              HTML layout ({{ TOKEN }} substitution, no logic)
static/             CSS, JS, icons, per-page backdrops — copied verbatim to site/
media/plates/       older plates, parked and not published
tools/
  shot.py           WebKitGTK screenshot helper (design review only)
  shot-prep.js      forces reveal animations on before a capture
  og.html           source for the social card
build.py            the whole build
site/               output — deploy this, or let Actions do it
```

## Writing a post

Create `content/posts/your-slug.md`:

```markdown
---
title: Your title
slug: your-slug            # optional, defaults to the filename
date: 2026-12-01
dek: One sentence that appears under the title and in the RSS description.
tags: detection, web
---

Body in markdown. `## h2` and `### h3` get anchors and appear in the
on-this-page rail when there are at least two h2s.
```

Supported markdown is deliberately small: paragraphs, `##`–`####` headings,
bold, italic, inline code, fenced code blocks with a language label, links,
images, ordered and unordered lists, blockquotes, tables, `---` rules, and raw
HTML blocks. Anything else renders as text, which is the point.

Add a tag label (e.g. `llm` → `LLM`) in `site.json` under `tagLabels`, and
choose its colour dot under `tagGroups` (`offense`, `defense`, `field`).

## Writing a cheatsheet

`content/cheatsheets/your-sheet.md`:

```markdown
---
title: Authorization logging checklist
slug: authorization-logging
area: Detection            # Detection | AI | Field | anything short
date: 2026-11-20
updated: 2026-11-20
dek: One sentence shown in the index and under the title.
tags: detection, logging, web
---
```

Cheatsheets get `/cheatsheets/<slug>/`, appear in the index, the home page
(three most recently updated) and on their tag pages under a "Cheatsheets"
group. Keep them shorter than a post: tables, checklists, commands.

## Adding a project

Edit `content/work.json`. Each entry takes `slug`, `title`, `meta`
(e.g. `"tooling · 2025"`), `order`, `featured`, `summary`, `tags`, `link`,
`linkLabel`, and a markdown `body`. The first four featured entries by `order`
appear on the home page; all of them appear on `/work/`.

## Deploying to GitHub Pages

**Option A — Actions (recommended).** Push this folder to
`github.com/ave-x/ave-x.github.io`, then in *Settings → Pages* set
*Source: GitHub Actions*. The included workflow runs `python3 build.py` on every
push to `main` and publishes `site/`.

**Option B — manual.** Run `python3 build.py` and commit the contents of
`site/` to the root of the Pages repository. `site/.nojekyll` is generated so
GitHub serves the files as-is.

Custom domain: add a file named `CNAME` inside `site/` (or in `static/`, which
is copied through) containing your domain, and update `url` in `site.json`
before building so canonical links, RSS and sitemap follow.

## Design notes

- Type: **Newsreader** (display and prose) and **IBM Plex Mono** (labels, meta,
  code). Loaded from Google Fonts; both have local fallbacks. Self-host the
  woff2 files if you want zero third-party requests.
- Palette: `#0c0b09` warm ground, `#e5b06a` sodium lamp, `#93aec7` dusk,
  `#f2ecdd` warm ink. Type carries the design.
- The "lit desk" atmosphere: a warm lamp glow and a faint 52px plot grid sit
  fixed behind everything (`body::before`), with one inline SVG `feTurbulence`
  grain layer on top — no image dependencies.
- Panels: the record rail, offense/defense lists, facts rail, TOC, contact
  list, code blocks and the footer CTA are raised instrument surfaces — dark
  plate, hairline edge, amber corner registration ticks (`--panel*` tokens).
- Each page has one backdrop image (`static/assets/bg/`), fixed, blurred 2px
  with a touch of sepia, behind a left-anchored scrim, at 0.32–0.46 opacity.
  The home page uses the sepia plate; projects uses the night city; writing
  and contact use the dusk mountains; about/tags use the misty peaks;
  cheatsheets uses the night sky; 404 uses the moonlit silhouette.
- The hero carries a live readout row: local Cairo time (`Intl`, updates every
  30s, degrades to static text if JS or Intl is unavailable) plus a slow lamp
  breathe and a pulsing signal dot.
- Motion is limited to a 0.75s reveal (staggered), the lamp breathe, the
  signal pulse and a 1px reading-progress bar; all disabled under
  `prefers-reduced-motion`.
- Every page is static HTML with a JSON-LD block, Open Graph tags, and a
  hand-written print stylesheet (panels print as ruled boxes, not dark
  plates). `site.css` and `site.js` are cache-busted with a content hash
  (`?v=<fingerprint>`).
- Writing tags are faceted: selecting one hides chips that have no matching post.

## Things to review before publishing

- The backdrops in `static/assets/bg/` are wallhaven wallpapers. Check each
  wallpaper's licence before publishing; swap the files (same names) if you
  want your own images instead.
- The repositories block on the projects page is a curated list in `build.py`
  (`REPOS`), not an automatic dump of every public repo — add or remove rows
  there when your GitHub changes. The MCP server and methodology projects
  have no public repo yet — add `link` in `content/work.json` when they do.
- The four posts are starter essays written in the first person from your CV.
  Read them as drafts: they are opinions and methodology, no fabricated
  disclosures or results, but they should sound like you before they go live.
- `site.json` stats (`06`, `02`, `03`, `02`) are read from your CV. Keep the
  numbers true or remove the strip.

## Licence

Code (build script, CSS, JS) — MIT. Writing and photographs — all rights
reserved.
