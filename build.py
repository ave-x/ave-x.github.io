#!/usr/bin/env python3
"""ave-x blog — the whole build, one file, no dependencies.

    python3 build.py            bake content/ into site/
    python3 build.py --serve    bake, then serve http://127.0.0.1:8123

content/   the words, as JSON (site.json, home.json, research.json, posts.json,
           writeups.json, pages.json, tags.json)
static/    css, js, icons — copied verbatim into site/assets/
theme/     nothing: the markup lives in the functions below

Everything is plain Python string building. No framework, no template engine,
no node_modules. Markdown body fields, if you add any, are not interpreted:
post and sheet bodies are HTML fragments, and that is the only thing the build
assumes about them.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape as xesc

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
OUT = ROOT / "site"

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# ----------------------------------------------------------------- helpers


# --------------------------------------------------------------------- icons
# Hand-drawn line icons, one grid (24), one stroke. No icon font, no sprite
# file, no network: each one is a few inline paths that inherit currentColor.
ICONS = {
    "github": '<circle cx="6" cy="5.6" r="2.4"/><circle cx="6" cy="18.4" r="2.4"/>'
              '<circle cx="18" cy="6.4" r="2.4"/><path d="M6 8v8.4"/>'
              '<path d="M18 8.8v.6a5.6 5.6 0 0 1-5.6 5.6H8.4"/>',
    "linkedin": '<rect x="3.2" y="3.2" width="17.6" height="17.6" rx="2.6"/>'
                '<path d="M8.2 7.2v.4"/>'
                '<path d="M8.2 10.6v6.1"/><path d="M12.2 16.7v-6.1"/>'
                '<path d="M12.2 13.4c0-1.6 1-2.8 2.4-2.8s2.3 1.2 2.3 2.8v3.3"/>',
    "htb": '<path d="M12 2.9 20.3 7.5v9L12 21.1 3.7 16.5v-9z"/>'
           '<path d="M3.7 7.5 12 12.1l8.3-4.6M12 12.1v9"/>',
    "hackerone": '<circle cx="12" cy="12" r="6.4"/><circle cx="12" cy="12" r="1.4"/>'
                 '<path d="M12 2.6v3.1M12 18.3v3.1M2.6 12h3.1M18.3 12h3.1"/>',
    "bugcrowd": '<rect x="8.3" y="8.2" width="7.4" height="11.6" rx="3.7"/>'
                '<path d="M12 8.4v11.2"/>'
                '<path d="m8.7 5.3 1.6 1.8M15.3 5.3l-1.6 1.8"/>'
                '<path d="M8.3 11H4.4M15.7 11h3.9M8.3 15.4H4.4M15.7 15.4h3.9"/>'
                '<path d="m8.7 19.1-3 1.9M15.3 19.1l3 1.9"/>',
    "mail": '<rect x="3" y="5.4" width="18" height="13.2" rx="1.6"/>'
            '<path d="m3.7 6.6 8.3 6.5 8.3-6.5"/>',
    "moon": '<path d="M20.3 14.9A8.5 8.5 0 0 1 9.1 3.7a8.5 8.5 0 1 0 11.2 11.2z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/>'
           '<path d="M12 2.6v2.3M12 19.1v2.3M2.6 12h2.3M19.1 12h2.3'
           'M5.4 5.4 7 7M17 17l1.6 1.6M18.6 5.4 17 7M7 17l-1.6 1.6"/>',
}

# a colophon link label -> its icon; anything unlisted stays a word link
LINK_ICONS = {
    "github": "github", "linkedin": "linkedin", "hack the box": "htb",
    "hackerone": "hackerone", "bugcrowd": "bugcrowd", "email": "mail",
}


def icon(name: str, extra: str = "") -> str:
    cls = f"ico {extra}".strip()
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" '
            f'focusable="false">{ICONS[name]}</svg>')


def colophon_link(label: str, href: str) -> str:
    key = LINK_ICONS.get(label.strip().lower())
    if not key:
        return f'<a href="{esc(href)}">{esc(label)}</a>'
    return (f'<a class="icon-link" href="{esc(href)}" title="{esc(label)}">'
            f'{icon(key)}<span class="sr-only">{esc(label)}</span></a>')


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def load(name):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def short_date(iso: str) -> str:
    """2026-11-26 -> 26 nov 2026"""
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def idx_attr(i: int) -> str:
    return f"{i:02d}"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def strip_tags(fragment: str) -> str:
    return re.sub(r"<[^>]+>", "", fragment)


def toc_from_body(body: str):
    """Every <h2 id="..."> in the body, in order, as (id, text)."""
    out = []
    cleaned = re.sub(r'<a class="h-anchor"[^>]*>.*?</a>', "", body, flags=re.S)
    for m in re.finditer(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', cleaned, re.S):
        text = html.unescape(strip_tags(m.group(2))).strip()
        out.append((m.group(1), text))
    return out


def ids_in(fragment: str):
    return set(re.findall(r'\sid="([^"]+)"', fragment))


# ------------------------------------------------------------------ content
SITE = load("site.json")
HOME = load("home.json")
PAGES = load("pages.json")
TAGS_RAW = load("tags.json")
RESEARCH = load("research.json")
POSTS_FILE = load("posts.json")
WRITEUPS = load("writeups.json")

POSTS = sorted(POSTS_FILE["items"], key=lambda p: p["date"], reverse=True)
SHEETS = WRITEUPS["items"]
RESEARCH_ITEMS = RESEARCH["items"]

TAG_INFO = {}      # key -> {label, group}
TAG_GROUPS = []    # [{id, title, desc, tags: [...]}]
for group in TAGS_RAW["groups"]:
    TG = {"id": group["id"], "title": group["title"], "desc": group["desc"], "tags": []}
    for t in group["tags"]:
        TAG_INFO[t["key"]] = {"label": t["label"], "group": group["id"]}
        TG["tags"].append(t["key"])
    TAG_GROUPS.append(TG)
ALL_TAGS = list(TAG_INFO)
TAG_COUNT = len(ALL_TAGS)


def tag_label(key: str) -> str:
    return TAG_INFO[key]["label"] if key in TAG_INFO else key


def tag_group(key: str) -> str:
    return TAG_INFO[key]["group"] if key in TAG_INFO else "other"


def tag_html(keys, cls: str = "tags") -> str:
    if not keys:
        return ""
    links = "".join(
        f'<a class="tag" data-group="{tag_group(k)}" href="/tags/{k}/">{esc(tag_label(k))}</a>'
        for k in keys
    )
    return f'<p class="{cls}">{links}</p>'


# tag -> what is filed under it (research items, writeups, posts)
TAG_INDEX = {k: {"research": [], "writeups": [], "posts": []} for k in ALL_TAGS}
for item in RESEARCH_ITEMS:
    for k in item["tags"]:
        if k in TAG_INDEX:
            TAG_INDEX[k]["research"].append(item)
for sheet in SHEETS:
    for k in sheet["tags"]:
        if k in TAG_INDEX:
            TAG_INDEX[k]["writeups"].append(sheet)
for post in POSTS:
    for k in post["tags"]:
        if k in TAG_INDEX:
            TAG_INDEX[k]["posts"].append(post)
TAG_TOTAL = {k: sum(len(v) for v in d.values()) for k, d in TAG_INDEX.items()}

# writeup "area" -> shelf colour (Detection/AI/Field)
AREA_GROUP = {"detection": "defense", "ai": "offense", "field": "field"}


def area_group(area: str) -> str:
    return AREA_GROUP.get(area.strip().lower(), "other")


# ------------------------------------------------------------- page chrome


def fingerprint() -> str:
    sha = hashlib.sha256()
    for name in ("site.css", "site.js"):
        sha.update((STATIC / "assets" / name).read_bytes())
    return sha.hexdigest()[:12]


def masthead(active: str) -> str:
    links = [
        ("home", "/", "Home"),
        ("research", "/research/", "Research"),
        ("analysis", "/analysis/", "Analysis"),
        ("writeups", "/ctf-writeups/", "CTF Writeups"),
        ("others", "/others/", "Other"),
    ]
    nav = "".join(
        f'<a href="{href}"' + (' aria-current="page"' if key == active else "") + f">{label}</a>"
        for key, href, label in links
    )
    mail = f'<a class="nav__mail" href="mailto:{SITE["email"]}">Email</a>'
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="masthead">
  <div class="sheet masthead__in">
    <a class="brand" href="/" aria-label="{esc(SITE['docTitle'])} — home">
      <img class="brand__mark" src="/assets/logo-knight.png" alt="" width="26" height="26">
      <span class="brand__name">{esc(SITE['wordmark']['name'])}</span>
      <span class="brand__sub">{esc(SITE['wordmark']['sub'])}</span>
    </a>
    <nav class="nav" aria-label="Primary">{nav}{mail}</nav>
    <button class="theme-btn" type="button" data-theme-toggle aria-label="Switch to night setting" title="Night setting">{icon("moon", "i-moon")}{icon("sun", "i-sun")}</button>
  </div>
</header>"""


def colophon() -> str:
    c = HOME["colophon"]
    def _col(col):
        items = [colophon_link(l["label"], l["href"]) for l in col["links"]]
        if all(LINK_ICONS.get(l["label"].strip().lower()) for l in col["links"]):
            items = ['<div class="icon-row">' + "".join(items) + "</div>"]
        return ('<div class="colophon__col"><span class="label">' + esc(col["head"])
                + "</span>" + "".join(items) + "</div>")

    cols = "".join(_col(col) for col in c["cols"])
    return f"""<footer class="colophon">
  <div class="sheet">
    <p class="signature">{esc(SITE['name'])}</p>
    <p class="kicker">{esc(c['kicker'])}</p>
    <p class="colophon__line">{esc(c['line'])}</p>
    <a class="colophon__mail" href="mailto:{esc(SITE['email'])}">{esc(SITE['email'])}</a>
    <div class="colophon__cols">{cols}</div>
    <p class="colophon__fine">Hand-built static site — no framework, no analytics, no cookies, no third-party requests.</p>
  </div>
</footer>"""


def jsonld(data) -> str:
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>"


PERSON_LD = {
    "@context": "https://schema.org",
    "@type": "Person",
    "name": SITE["name"],
    "alternateName": SITE["handle"],
    "jobTitle": "Purple Team Security Engineer",
    "description": SITE["description"],
    "url": SITE["url"],
    "email": "mailto:" + SITE["email"],
    "address": {"@type": "PostalAddress", "addressCountry": "EG"},
    "knowsAbout": [
        "application security",
        "penetration testing",
        "Active Directory security",
        "Android security",
        "AI security",
        "detection engineering",
        "hardware security",
    ],
    "sameAs": [
        SITE["links"]["github"],
        SITE["links"]["linkedin"],
        SITE["links"]["hackerone"],
        SITE["links"]["bugcrowd"],
        SITE["links"]["hackthebox"],
    ],
}


def page(
    *,
    title: str,
    desc: str,
    path: str,
    body_class: str,
    main: str,
    active: str = "",
    og_type: str = "website",
    ld=None,
    with_colophon: bool = True,
    progress: bool = False,
) -> str:
    """Assemble one complete document."""
    v = VERSION
    full_title = esc(SITE["docTitle"]) if title is None else esc(title)
    canonical = SITE["url"] + path
    ld_block = jsonld(ld) if ld else ""
    prog = '<div class="progress" aria-hidden="true"><span id="progress-bar"></span></div>\n' if progress else ""
    footer = "\n" + colophon() if with_colophon else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:site_name" content="{esc(SITE['wordmark']['name'])}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{SITE['url']}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{full_title}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE['url']}/assets/og.png">
<meta name="theme-color" content="#f5f1e8">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="avex — analysis" href="/feed.xml">
<script>try{{var t=localStorage.getItem("avex-theme");if(t==="night")document.documentElement.dataset.theme="night"}}catch(e){{}}</script>
<link rel="stylesheet" href="/assets/site.css?v={v}">
{ld_block}
<meta name="generator" content="hand-written html, python3 build.py">
</head>
<body class="{body_class}">
{masthead(active)}
<main id="main">
{prog}{main}
</main>{footer}
<script src="/assets/site.js?v={v}" defer></script>
</body>
</html>
"""


# -------------------------------------------------------------- home page


def build_home() -> str:
    rec = HOME["record"]
    rows = "".join(f"<div><dt>{esc(r['k'])}</dt><dd>{esc(r['v'])}</dd></div>" for r in rec["rows"])
    # the lede is printed as a statement plus its supporting sentence
    m = re.match(r"(.+?\.)\s+(.+)", HOME["lede"], re.S)
    statement, sub = (m.group(1), m.group(2)) if m else (HOME["lede"], "")

    sections = [
        ("01", "/research/", RESEARCH["title"], RESEARCH["lede"], plural(len(RESEARCH_ITEMS), "entry")),
        ("02", "/analysis/", POSTS_FILE["title"], POSTS_FILE["lede"], plural(len(POSTS), "post")),
        ("03", "/ctf-writeups/", WRITEUPS["title"], WRITEUPS["lede"], plural(len(SHEETS), "note")),
        ("04", "/others/", PAGES["others"]["title"], PAGES["others"]["empty"], "—"),
    ]
    total_entries = len(RESEARCH_ITEMS) + len(POSTS) + len(SHEETS)
    rows_html = "".join(
        f'''<a class="trow" href="{href}">
  <span class="trow__num">{num}</span>
  <span class="trow__title">{esc(title)}</span>
  <span class="trow__dots" aria-hidden="true"></span>
  <span class="trow__count">{esc(count)}</span>
  <span class="trow__desc">{esc(desc)}</span>
</a>'''
        for num, href, title, desc, count in sections
    )

    main = f'''<section class="hero sheet">
  <h1 class="sr-only">{esc(SITE['name'])}</h1>
  <div class="hero__main">
    <p class="kicker">{esc(HOME['kicker'])}</p>
    <p class="hero__lede">{esc(statement)}</p>
    {f'<p class="hero__sub">{esc(sub)}</p>' if sub else ''}
    <p class="hero__signal">
      <span><b class="dot" aria-hidden="true"></b>{esc(HOME['where'])}</span>
    </p>
  </div>
</section>

<section class="record-strip sheet" aria-label="Record">
  <div class="record-strip__head"><span class="label">{esc(rec['head'][0])}</span><span class="mono">{esc(rec['head'][1])}</span></div>
  <dl class="record-strip__grid">
    {rows}
  </dl>
  <p class="record-strip__foot"><span><b class="dot dot--open" aria-hidden="true"></b>{esc(rec['status'])}</span><a href="mailto:{esc(SITE['email'])}">Email</a></p>
</section>

<section class="contents sheet" aria-label="Index">
  <div class="contents__head"><span class="label">Index</span><span class="mono">{plural(total_entries, "entry")}</span></div>
  {rows_html}
</section>'''

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {k: v for k, v in PERSON_LD.items() if k != "@context"},
            {
                "@type": "WebSite",
                "name": SITE["docTitle"],
                "url": SITE["url"],
                "author": {"@type": "Person", "name": SITE["name"]},
                "inLanguage": "en",
            },
        ],
    }
    return page(
        title=None,
        desc=SITE["description"],
        path="/",
        body_class="page-home",
        main=main,
        active="home",
        ld=ld,
    )


# ---------------------------------------------------------- research page


def research_entry(item: dict, i: int) -> str:
    parts = ""
    for part in item["parts"]:
        if part["label"]:
            parts += f'<h4>{esc(part["label"])}</h4>\n{part["html"]}\n'
        else:
            parts += part["html"] + "\n"
    foot = ""
    if item.get("link"):
        foot = f'<p class="entry__foot"><a class="entry__repo" href="{esc(item["link"]["href"])}" rel="noopener">{esc(item["link"]["label"])}</a></p>'
    return f'''<article class="sheet entry" id="{esc(item['slug'])}">
  <header class="entry__head">
    <div class="entry__meta"><span class="entry__num">{idx_attr(i)}</span><span class="entry__kind">{esc(item['meta'])}</span>{tag_html(item['tags'])}</div>
    <h2 class="entry__title">{esc(item['title'])}</h2>
    <p class="entry__summary">{esc(item['summary'])}</p>
  </header>
  <div class="entry__body">
{parts.strip()}
  </div>
  {foot}
</article>'''


def build_research() -> str:
    years = sorted({m["meta"].split("·")[-1].strip() for m in RESEARCH_ITEMS if "·" in m["meta"]})
    span = f"{years[0]} — {years[-1]}" if len(years) > 1 else (years[0] if years else "")

    index_items = "".join(
        f'<li><a href="#{esc(it["slug"])}"><span class="rn">{idx_attr(i)}</span>'
        f'<span class="rt">{esc(it["title"])}</span><span class="rd" aria-hidden="true"></span>'
        f'<span class="rm">{esc(it["meta"])}</span></a></li>'
        for i, it in enumerate(RESEARCH_ITEMS, 1)
    )
    entries = "\n".join(research_entry(it, i) for i, it in enumerate(RESEARCH_ITEMS, 1))
    repos = "".join(
        f'<a class="repo" href="{esc(r["href"])}" rel="noopener"><span class="repo__name">{esc(r["name"])}</span><span class="repo__kind">{esc(r["kind"])}</span></a>'
        for r in RESEARCH["repos"]
    )
    main = f'''<header class="sheet page-head">
  <h1 class="page-title">{esc(RESEARCH['title'])}</h1>
  <p class="page-lede">{esc(RESEARCH['lede'])}</p>
  <div class="page-meta"><span class="label">{plural(len(RESEARCH_ITEMS), "entry")}</span><span class="mono">{esc(span)}</span></div>
</header>

<nav class="sheet rindex" aria-label="Entries on this page">
  <div class="contents__head"><span class="label">Index</span><span class="mono">01 — {idx_attr(len(RESEARCH_ITEMS))}</span></div>
  <ol>
{index_items}
  </ol>
</nav>

{entries}

<section class="sheet repos" aria-label="Repositories">
  <div class="contents__head"><span class="label">{esc(RESEARCH['reposHead'])}</span><span class="mono">{len(RESEARCH['repos'])}</span></div>
  <div class="repos__grid">{repos}</div>
</section>'''

    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": RESEARCH["title"],
        "description": RESEARCH["desc"],
        "url": SITE["url"] + "/research/",
        "mainEntity": [
            {"@type": "CreativeWork", "name": it["title"], "description": it["summary"], "url": SITE["url"] + "/research/#" + it["slug"]}
            for it in RESEARCH_ITEMS
        ],
    }
    return page(
        title=f"Research — {SITE['docTitle']}",
        desc=RESEARCH["desc"],
        path="/research/",
        body_class="page-research",
        main=main,
        active="research",
        ld=ld,
    )


# ------------------------------------------------------------- list rows


def post_row(post: dict) -> str:
    tags = " ".join(post["tags"])
    mins = post["readText"].replace(" read", "")
    return f'''<article class="prow" data-tags="{esc(tags)}">
  <time class="prow__date" datetime="{esc(post['date'])}">{esc(post['dateText'])}</time>
  <div class="prow__body">
    <h3 class="prow__title"><a href="/analysis/{esc(post['slug'])}/">{esc(post['title'])}</a></h3>
    <p class="prow__dek">{esc(post['dek'])}</p>
    {tag_html(post['tags'])}
  </div>
  <p class="prow__meta">{esc(mins)}</p>
</article>'''


def sheet_row(sheet: dict) -> str:
    return f'''<article class="prow">
  <span class="prow__area"><span class="area" data-group="{area_group(sheet['area'])}">{esc(sheet['area'])}</span></span>
  <div class="prow__body">
    <h3 class="prow__title"><a href="/ctf-writeups/{esc(sheet['slug'])}/">{esc(sheet['title'])}</a></h3>
    <p class="prow__dek">{esc(sheet['dek'])}</p>
    {tag_html(sheet['tags'])}
  </div>
  <p class="prow__meta">{esc(sheet['updatedText'])}</p>
</article>'''


def build_analysis() -> str:
    chips = "".join(
        f'<button class="chip" type="button" data-tag="{esc(k)}" aria-pressed="false">{esc(tag_label(k))}</button>'
        for k in sorted({k for p in POSTS for k in p["tags"]}, key=lambda k: k)
    )
    rows = "\n".join(post_row(p) for p in POSTS)
    years = sorted({p["date"][:4] for p in POSTS})
    span = f"{years[0]} — {years[-1]}" if len(years) > 1 else years[0]
    main = f'''<header class="sheet page-head">
  <h1 class="page-title">{esc(POSTS_FILE['title'])}</h1>
  <p class="page-lede">{esc(POSTS_FILE['lede'])}</p>
  <div class="page-meta"><span class="label">{plural(len(POSTS), "post")}</span><span class="mono">{esc(span)}</span></div>
</header>

<div class="sheet">
  <div class="filter">
    <span class="label">Filter</span>
    <p class="filter__status" id="filter-status" aria-live="polite">{plural(len(POSTS), "post")}</p>
    <button class="chip is-on" type="button" data-tag="" aria-pressed="true">All</button>
    {chips}
  </div>
  <div id="post-list">
{rows}
  </div>
  <p class="filter__empty" id="filter-empty" hidden>Nothing filed under that tag yet.</p>
</div>'''

    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": POSTS_FILE["title"],
        "description": POSTS_FILE["desc"],
        "url": SITE["url"] + "/analysis/",
        "mainEntity": [
            {"@type": "BlogPosting", "headline": p["title"], "url": SITE["url"] + "/analysis/" + p["slug"] + "/", "datePublished": p["date"]}
            for p in POSTS
        ],
    }
    return page(
        title=f"Analysis — {SITE['docTitle']}",
        desc=POSTS_FILE["desc"],
        path="/analysis/",
        body_class="page-analysis",
        main=main,
        active="analysis",
        ld=ld,
    )


def build_writeups() -> str:
    rows = "\n".join(sheet_row(s) for s in SHEETS)
    years = sorted({s["date"][:4] for s in SHEETS if s.get("date")})
    span = f"{years[0]} — {years[-1]}" if len(years) > 1 else (years[0] if years else "")
    main = f'''<header class="sheet page-head">
  <h1 class="page-title">{esc(WRITEUPS['title'])}</h1>
  <p class="page-lede">{esc(WRITEUPS['lede'])}</p>
  <div class="page-meta"><span class="label">{plural(len(SHEETS), "note")}</span><span class="mono">{esc(span)}</span></div>
</header>

<div class="sheet">
{rows}
  <p class="feed-note">{WRITEUPS['note']}</p>
</div>'''

    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": WRITEUPS["title"],
        "description": WRITEUPS["desc"],
        "url": SITE["url"] + "/ctf-writeups/",
    }
    return page(
        title=f"CTF Writeups — {SITE['docTitle']}",
        desc=WRITEUPS["desc"],
        path="/ctf-writeups/",
        body_class="page-writeups",
        main=main,
        active="writeups",
        ld=ld,
    )


# ------------------------------------------------------------- a reading page


def toc_html(body: str) -> str:
    entries = toc_from_body(body)
    if len(entries) < 2:
        return ""
    items = "".join(
        f'<li><a href="#{esc(i)}" data-toc><span class="toc__n">{idx_attr(n)}</span><span>{esc(t)}</span></a></li>'
        for n, (i, t) in enumerate(entries, 1)
    )
    return f'''<aside class="rail">
  <nav class="toc" aria-label="On this page">
    <p class="toc__head">On this page</p>
    <ol class="toc__list">{items}</ol>
  </nav>
</aside>'''


def build_post(post: dict, newer: dict | None, older: dict | None) -> str:
    pager_items = ""
    if newer:
        pager_items += f'''<a class="pager__item pager__item--prev" href="/analysis/{esc(newer['slug'])}/">
    <span class="pager__dir">Newer</span>
    <span class="pager__title">{esc(newer['title'])}</span>
  </a>'''
    if older:
        pager_items += f'''<a class="pager__item pager__item--next" href="/analysis/{esc(older['slug'])}/">
    <span class="pager__dir">Older</span>
    <span class="pager__title">{esc(older['title'])}</span>
  </a>'''
    main = f'''<article class="post">
  <header class="sheet post-head">
    <p class="post-head__meta"><time datetime="{esc(post['date'])}">{esc(post['dateText'])}</time><span class="sep" aria-hidden="true">·</span><span>{esc(post['readText'])}</span></p>
    <h1 class="post-title">{esc(post['title'])}</h1>
    <p class="post-dek">{esc(post['dek'])}</p>
    {tag_html(post['tags'])}
  </header>

  <div class="sheet post-grid">
    <div class="prose" id="article-body">
{post['body']}
    </div>
    {toc_html(post['body'])}
  </div>

  <footer class="sheet post-foot">
    {f'<nav class="pager" aria-label="More analysis">{pager_items}</nav>' if pager_items else ''}
    <p class="post-back backlink"><a href="/analysis/">Back to Analysis</a></p>
  </footer>
</article>'''
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["dek"],
        "datePublished": post["date"],
        "dateModified": post["date"],
        "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
        "publisher": {"@type": "Person", "name": SITE["name"]},
        "mainEntityOfPage": SITE["url"] + "/analysis/" + post["slug"] + "/",
        "keywords": ", ".join(tag_label(k) for k in post["tags"]),
        "wordCount": len(strip_tags(post["body"]).split()),
    }
    return page(
        title=f"{post['title']} — {SITE['docTitle']}",
        desc=post["dek"],
        path=f"/analysis/{post['slug']}/",
        body_class="page-post",
        main=main,
        active="analysis",
        og_type="article",
        ld=ld,
        progress=True,
    )


def build_sheet(sheet: dict) -> str:
    main = f'''<article class="post">
  <header class="sheet post-head">
    <p class="post-head__meta"><span>Cheatsheet</span><span class="sep" aria-hidden="true">·</span><span class="area" data-group="{area_group(sheet['area'])}">{esc(sheet['area'])}</span></p>
    <h1 class="post-title">{esc(sheet['title'])}</h1>
    <p class="post-dek">{esc(sheet['dek'])}</p>
    <p class="sheet-meta">Updated {esc(sheet['updatedText'])}<span class="sep" aria-hidden="true">·</span>{esc(sheet['readText'])}</p>
    {tag_html(sheet['tags'])}
  </header>

  <div class="sheet post-grid">
    <div class="prose" id="article-body">
{sheet['body']}
    </div>
    {toc_html(sheet['body'])}
  </div>

  <footer class="sheet post-foot">
    <p class="post-back backlink"><a href="/ctf-writeups/">All CTF Writeups</a></p>
  </footer>
</article>'''
    ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": sheet["title"],
        "description": sheet["dek"],
        "dateModified": sheet["date"] or "",
        "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
        "mainEntityOfPage": SITE["url"] + "/ctf-writeups/" + sheet["slug"] + "/",
        "keywords": ", ".join(tag_label(k) for k in sheet["tags"]),
    }
    return page(
        title=f"{sheet['title']} — {SITE['docTitle']}",
        desc=sheet["dek"],
        path=f"/ctf-writeups/{sheet['slug']}/",
        body_class="page-sheet",
        main=main,
        active="writeups",
        og_type="article",
        ld=ld,
        progress=True,
    )


# ------------------------------------------------------------------- tags


def build_tags() -> str:
    groups = ""
    for g in TAG_GROUPS:
        rows = "".join(
            f'<li><a href="/tags/{esc(k)}/"><span class="tname">{esc(tag_label(k))}</span>'
            f'<span class="ldots" aria-hidden="true"></span><span class="tcount">{idx_attr(TAG_TOTAL[k])}</span></a></li>'
            for k in g["tags"]
        )
        groups += f'''<section class="tgroup tgroup--{g['id']}">
    <div class="tgroup__head"><h2>{esc(g['title'])}</h2><span class="tgroup__desc">{esc(g['desc'])}</span></div>
    <ul class="tledger">{rows}</ul>
  </section>'''
    T = PAGES["tags"]
    main = f'''<header class="sheet page-head">
  <p class="kicker">{esc(T['kicker'])}</p>
  <h1 class="page-title">{esc(T['title'])}</h1>
  <p class="page-lede">{esc(T['lede'])}</p>
</header>

<div class="sheet">
  <div class="tgroups">
  {groups}
  </div>
  <p class="tag-total">{TAG_COUNT} tags in total.</p>
</div>'''
    return page(
        title=f"Tags — {SITE['docTitle']}",
        desc=T["desc"],
        path="/tags/",
        body_class="page-tags",
        main=main,
        ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": "Tags", "url": SITE["url"] + "/tags/"},
    )


def erow(item: dict, n: int) -> str:
    return f'''<article class="erow">
  <span class="erow__num">{idx_attr(n)}</span>
  <div>
    <h3 class="erow__title"><a href="/research/#{esc(item['slug'])}">{esc(item['title'])}</a></h3>
    <p class="erow__meta">{esc(item['meta'])}</p>
    <p class="erow__desc">{esc(item['summary'])}</p>
    {tag_html(item['tags'])}
  </div>
</article>'''


def build_tag_page(key: str) -> str:
    label = tag_label(key)
    bucket = TAG_INDEX[key]
    n = TAG_TOTAL[key]
    body = ""
    if bucket["research"]:
        body += '<h2 class="tsub">Research</h2>\n' + "\n".join(erow(it, i) for i, it in enumerate(bucket["research"], 1))
    if bucket["writeups"]:
        body += '\n<h2 class="tsub">CTF Writeups</h2>\n' + "\n".join(sheet_row(s) for s in bucket["writeups"])
    if bucket["posts"]:
        body += '\n<h2 class="tsub">Analysis</h2>\n' + "\n".join(post_row(p) for p in bucket["posts"])
    main = f'''<header class="sheet page-head">
  <p class="kicker">Tag</p>
  <h1 class="page-title">{esc(label)}</h1>
  <p class="page-lede">{n} entries filed under this tag.</p>
</header>

<div class="sheet">
{body}
  <p class="more backlink"><a href="/tags/">All tags</a></p>
</div>'''
    return page(
        title=f"{label} — {SITE['docTitle']}",
        desc=f"Analysis and research tagged {label}.",
        path=f"/tags/{key}/",
        body_class="page-tag",
        main=main,
        ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": label, "url": SITE["url"] + f"/tags/{key}/"},
    )


# ------------------------------------------------------- about, contact, etc


def build_about() -> str:
    A = PAGES["about"]
    facts = "".join(f"<div><dt>{esc(f['k'])}</dt><dd>{esc(f['v'])}</dd></div>" for f in A["facts"])
    main = f'''<header class="sheet page-head">
  <p class="kicker">{esc(A['kicker'])}</p>
  <h1 class="page-title">{esc(A['title'])}</h1>
  <p class="page-lede">{esc(A['lede'])}</p>
</header>

<div class="sheet post-grid">
  <div class="prose" id="article-body">
{A['body']}
  </div>
  <aside class="rail facts" aria-label="Facts">
    <dl>{facts}</dl>
    <p class="tiny">{esc(A['updatedText'])}</p>
  </aside>
</div>'''
    return page(
        title=f"About — {SITE['docTitle']}",
        desc=A["desc"],
        path="/about/",
        body_class="page-about",
        main=main,
        ld={"@context": "https://schema.org", "@type": "AboutPage", "mainEntity": {"@type": "Person", "name": SITE["name"]}, "url": SITE["url"] + "/about/"},
    )


def build_contact() -> str:
    C = PAGES["contact"]
    places = "".join(
        f'<li><a class="place" href="{esc(r["href"])}" rel="noopener"><span class="place__label">{esc(r["label"])}</span><span class="place__handle">{esc(r["handle"])}</span><span class="place__arrow" aria-hidden="true">↗</span></a></li>'
        for r in C["rows"]
    )
    notes = ""
    for note in C["notes"]:
        if "items" in note:
            inner = "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in note["items"]) + "</ul>"
        else:
            inner = "".join(f"<p>{p}</p>" for p in note["paras"])
        notes += f'<div class="note"><h2>{esc(note["title"])}</h2>{inner}</div>'
    main = f'''<header class="sheet page-head">
  <p class="kicker">{esc(C['kicker'])}</p>
  <h1 class="page-title">{esc(C['title'])}</h1>
  <p class="page-lede">{esc(C['lede'])}</p>
</header>

<div class="sheet">
  <div class="mailbox">
    <p class="label">{esc(C['mailLabel'])}</p>
    <a class="mailbox__addr" href="mailto:{esc(SITE['email'])}">{esc(SITE['email'])}</a>
  </div>
  <ul class="places">{places}</ul>
  <div class="notes">{notes}</div>
</div>'''
    return page(
        title=f"Contact — {SITE['docTitle']}",
        desc=C["desc"],
        path="/contact/",
        body_class="page-contact",
        main=main,
        ld={"@context": "https://schema.org", "@type": "ContactPage", "url": SITE["url"] + "/contact/", "mainEntity": {"@type": "Person", "name": SITE["name"], "email": SITE["email"]}},
    )


def build_others() -> str:
    O = PAGES["others"]
    main = f'''<header class="sheet page-head">
  <h1 class="page-title">{esc(O['title'])}</h1>
</header>

<div class="sheet">
  <p class="empty">{esc(O['empty'])}</p>
</div>'''
    return page(
        title=f"{O['title']} — {SITE['docTitle']}",
        desc=O["desc"],
        path="/others/",
        body_class="page-others",
        main=main,
        active="others",
        ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": O["title"], "url": SITE["url"] + "/others/"},
    )


def build_404() -> str:
    N = PAGES["notfound"]
    links = "".join(f'<a href="{esc(l["href"])}">{esc(l["label"])}</a>' for l in N["links"])
    main = f'''<section class="nf sheet">
  <p class="kicker">{esc(N['kicker'])}</p>
  <h1 class="nf__title">{esc(N['titleA'])}<br><em>{esc(N['titleB'])}</em></h1>
  <p class="nf__copy">{esc(N['copy'])}</p>
  <p class="nf__links">{links}</p>
</section>'''
    return page(
        title=f"{N['docTitle']} — {SITE['docTitle']}",
        desc=N["desc"],
        path="/404.html",
        body_class="page-404",
        main=main,
        ld=None,
    )


# ---------------------------------------------------------- feed and friends


def build_feed() -> str:
    now = datetime.now(timezone.utc)

    def rfc(iso: str) -> str:
        d = date.fromisoformat(iso)
        return format_datetime(datetime(d.year, d.month, d.day, 9, 0, tzinfo=timezone.utc), usegmt=True)

    items = ""
    for p in POSTS:
        items += f'''<item>
  <title>{xesc(p['title'])}</title>
  <link>{SITE['url']}/analysis/{p['slug']}/</link>
  <guid isPermaLink="true">{SITE['url']}/analysis/{p['slug']}/</guid>
  <pubDate>{rfc(p['date'])}</pubDate>
  <description>{xesc(p['dek'])}</description>
  <content:encoded><![CDATA[{p['body']}]]></content:encoded>
</item>
'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{xesc(SITE['name'])} — analysis</title>
  <link>{SITE['url']}/analysis/</link>
  <description>{xesc(SITE['description'])}</description>
  <language>en</language>
  <lastBuildDate>{format_datetime(now, usegmt=True)}</lastBuildDate>
  <atom:link href="{SITE['url']}/feed.xml" rel="self" type="application/rss+xml"/>
{items}</channel>
</rss>
'''


def build_sitemap(paths) -> str:
    newest = POSTS[0]["date"]
    rows = "".join(
        f"  <url><loc>{SITE['url']}{p}</loc><lastmod>{lastmod}</lastmod></url>\n"
        for p, lastmod in paths
    )
    return f'''<?xml version="1.0" encoding="utf-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{rows}</urlset>
'''


ROBOTS = f"""User-agent: *
Allow: /

Sitemap: {SITE['url']}/sitemap.xml
"""


def build_humans() -> str:
    return f"""/* TEAM */
  Security engineer: Abdelrahman Khaled ({SITE['handle']})
  Contact: {SITE['email']}
  Location: {SITE['location']}

/* SITE */
  Last update: {date.today().isoformat()}
  Language: English
  Doctype: HTML5
  Standards: hand-written HTML, CSS, vanilla JavaScript
  Components: none
  Software: python3 build.py
"""


def build_manifest() -> str:
    return json.dumps(
        {
            "name": f"{SITE['name']} — {SITE['docTitle']}",
            "short_name": SITE["wordmark"]["name"],
            "description": SITE["description"],
            "start_url": "/",
            "display": "minimal-ui",
            "background_color": "#f5f1e8",
            "theme_color": "#f5f1e8",
            "icons": [
                {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
            ],
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"


# --------------------------------------------------------------- assembling


VERSION = fingerprint()


def write(rel: str, text: str) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def copy_static() -> None:
    assets_out = OUT / "assets"
    if assets_out.exists():
        shutil.rmtree(assets_out)
    shutil.copytree(STATIC / "assets", assets_out)


def build_all() -> list[tuple[str, str]]:
    """Write every page; return [(url path, lastmod iso)] for the sitemap."""
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    copy_static()

    pages: list[tuple[str, str]] = []
    today = date.today().isoformat()
    newest_post = POSTS[0]["date"]

    write("index.html", build_home())
    pages.append(("/", newest_post))

    write("research/index.html", build_research())
    pages.append(("/research/", today))

    write("analysis/index.html", build_analysis())
    pages.append(("/analysis/", newest_post))

    for i, post in enumerate(POSTS):
        newer = POSTS[i - 1] if i > 0 else None
        older = POSTS[i + 1] if i + 1 < len(POSTS) else None
        write(f"analysis/{post['slug']}/index.html", build_post(post, newer, older))
        pages.append((f"/analysis/{post['slug']}/", post["date"]))

    write("ctf-writeups/index.html", build_writeups())
    pages.append(("/ctf-writeups/", max((s["date"] or today) for s in SHEETS)))

    for sheet in SHEETS:
        write(f"ctf-writeups/{sheet['slug']}/index.html", build_sheet(sheet))
        pages.append((f"/ctf-writeups/{sheet['slug']}/", sheet["date"] or today))

    write("others/index.html", build_others())
    pages.append(("/others/", today))

    write("about/index.html", build_about())
    pages.append(("/about/", today))

    write("contact/index.html", build_contact())
    pages.append(("/contact/", today))

    write("tags/index.html", build_tags())
    pages.append(("/tags/", today))

    for key in ALL_TAGS:
        write(f"tags/{key}/index.html", build_tag_page(key))
        pages.append((f"/tags/{key}/", today))

    write("404.html", build_404())
    write("feed.xml", build_feed())
    write("sitemap.xml", build_sitemap(pages))
    write("robots.txt", ROBOTS)
    write("humans.txt", build_humans())
    write("site.webmanifest", build_manifest())
    write(".nojekyll", "")
    return pages


# --------------------------------------------------- link and anchor check


def check_links() -> list[str]:
    """Every internal href and fragment must resolve inside site/."""
    problems: list[str] = []
    docs = {p: p.read_text(encoding="utf-8") for p in OUT.rglob("*.html")}
    ids = {p: ids_in(text) for p, text in docs.items()}

    def target_of(rel_url: str) -> Path | None:
        clean = rel_url.split("#")[0].split("?")[0]
        if not clean.startswith("/"):
            return None
        p = OUT / clean.lstrip("/")
        if clean.endswith("/") or p.is_dir():
            p = p / "index.html"
        return p

    for src, text in docs.items():
        for href in re.findall(r'href="([^"]+)"', text):
            if href.startswith(("http://", "https://", "mailto:", "data:", "tel:")):
                continue
            if not href.startswith("/") and not href.startswith("#"):
                continue
            if href.startswith("#"):
                frag = href[1:]
                if frag and frag not in ids[src]:
                    problems.append(f"{src.relative_to(OUT)} → missing anchor {href}")
                continue
            dest = target_of(href)
            if dest is None or not dest.exists():
                problems.append(f"{src.relative_to(OUT)} → missing target {href}")
                continue
            frag = href.split("#", 1)[1] if "#" in href else ""
            if frag and dest in ids and frag not in ids[dest]:
                problems.append(f"{src.relative_to(OUT)} → missing anchor {href}")
    return problems


# ------------------------------------------------------------------- serve


def serve(port: int = 8123) -> None:
    import http.server
    import socketserver

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(OUT), **kw)

        def log_message(self, *a):  # quiet
            pass

    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"serving {OUT} on http://127.0.0.1:{port}  (ctrl-c to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()


def main() -> int:
    pages = build_all()
    problems = check_links()
    files = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file())
    print(f"built {len(pages)} pages, {len(files)} files into {OUT}")
    if problems:
        print(f"{len(problems)} link problems:")
        for p in problems:
            print("  ", p)
        return 1
    print("links: every internal href and anchor resolves")
    if "--serve" in sys.argv:
        serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
