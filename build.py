#!/usr/bin/env python3
"""
ave-x — static site builder.

No dependencies. Python 3.9+ standard library only.

    python3 build.py            # write site/
    python3 build.py --serve    # build, then serve on http://127.0.0.1:8123

Content lives in content/ (markdown + front matter), layout in theme/,
styles and scripts in static/. Everything is baked to plain HTML so the
output works on GitHub Pages, or any dumb file server, with no runtime.

Template note: {{ TOKEN }} is substituted verbatim. Callers escape text and
pass HTML for layout slots; the builder does not guess.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import math
import re
import shutil
import sys
import unicodedata
from email.utils import format_datetime
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
THEME = ROOT / "theme"
STATIC = ROOT / "static"
OUT = ROOT / "site"

TODAY = dt.date.today()

# --------------------------------------------------------------------------
# small utilities
# --------------------------------------------------------------------------


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[-\s]+", "-", value) or "section"


def read_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def human_date(d: dt.date) -> str:
    return f"{d.day} {d.strftime('%b %Y').lower()}"


# --------------------------------------------------------------------------
# markdown (deliberately small subset: what this site actually uses)
# --------------------------------------------------------------------------

IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
CODE_RE = re.compile(r"`([^`]+)`")
STRONG_RE = re.compile(r"\*\*(.+?)\*\*")
EM_RE = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")


class Inline:
    """Inline markdown -> html. Everything it did not generate is escaped."""

    def __init__(self) -> None:
        self.kept: list[str] = []

    def keep(self, raw: str) -> str:
        self.kept.append(raw)
        return f"\x00{len(self.kept) - 1}\x00"

    def __call__(self, text: str) -> str:
        def img(m: re.Match) -> str:
            alt, src = m.group(1), m.group(2)
            return self.keep(
                f'<img class="prose-img" src="{esc(src)}" alt="{esc(alt)}" '
                f'loading="lazy" decoding="async">'
            )

        def link(m: re.Match) -> str:
            label, href = m.group(1), m.group(2)
            external = bool(re.match(r"^https?://", href))
            attrs = ' class="ext" rel="noopener noreferrer"' if external else ""
            return self.keep(f'<a href="{esc(href)}"{attrs}>{self(label)}</a>')

        def code(m: re.Match) -> str:
            return self.keep(f"<code>{esc(m.group(1))}</code>")

        text = CODE_RE.sub(code, text)
        text = IMG_RE.sub(img, text)
        text = LINK_RE.sub(link, text)
        text = esc(text)
        text = STRONG_RE.sub(r"<strong>\1</strong>", text)
        text = EM_RE.sub(r"<em>\1</em>", text)
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: self.kept[int(m.group(1))], text)
        return text


def md_to_html(source: str) -> tuple[str, list[tuple[int, str, str]]]:
    lines = source.replace("\r\n", "\n").split("\n")
    headings: list[tuple[int, str, str]] = []
    seen: dict[str, int] = {}
    inline = Inline()

    def heading_id(text: str) -> str:
        base = slugify(text)
        seen[base] = seen.get(base, 0) + 1
        return base if seen[base] == 1 else f"{base}-{seen[base]}"

    def blocks(chunk: list[str], nested: bool = False) -> str:
        out: list[str] = []
        buf: list[str] = []
        i = 0

        def flush() -> None:
            if buf:
                joined = " ".join(buf).strip()
                if joined:
                    out.append(f"<p>{inline(joined)}</p>")
                buf.clear()

        while i < len(chunk):
            raw = chunk[i]
            line = raw.strip()

            if not line:
                flush()
                i += 1
                continue

            if line.startswith("```"):
                flush()
                lang = line[3:].strip()
                i += 1
                code: list[str] = []
                while i < len(chunk) and not chunk[i].strip().startswith("```"):
                    code.append(chunk[i])
                    i += 1
                i += 1  # closing fence
                attr = f' data-lang="{esc(lang)}"' if lang else ""
                out.append(f"<pre{attr}><code>{esc(chr(10).join(code))}</code></pre>")
                continue

            m = re.match(r"^(#{2,4})\s+(.*)$", line)
            if m:
                flush()
                level = len(m.group(1))
                text = m.group(2).strip()
                hid = heading_id(re.sub(r"`|\*", "", text))
                if not nested:
                    headings.append((level, hid, text))
                out.append(
                    f'<h{level} id="{hid}">{inline(text)}'
                    f'<a class="h-anchor" href="#{hid}" aria-hidden="true">#</a></h{level}>'
                )
                i += 1
                continue

            if line in {"---", "***", "___"}:
                flush()
                out.append("<hr>")
                i += 1
                continue

            if line.startswith(">"):
                flush()
                quote: list[str] = []
                while i < len(chunk) and chunk[i].strip().startswith(">"):
                    quote.append(re.sub(r"^\s*>\s?", "", chunk[i]))
                    i += 1
                out.append(f"<blockquote>{blocks(quote, nested=True)}</blockquote>")
                continue

            if re.match(r"^([-*]|\d+\.)\s+", line):
                flush()
                ordered = bool(re.match(r"^\d+\.\s+", line))
                tag = "ol" if ordered else "ul"
                items: list[str] = []
                while i < len(chunk):
                    cand = re.match(r"^(?:[-*]|\d+\.)\s+(.*)$", chunk[i].strip())
                    if not cand:
                        break
                    items.append(f"<li>{inline(cand.group(1))}</li>")
                    i += 1
                out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
                continue

            if (
                line.startswith("|")
                and i + 1 < len(chunk)
                and re.match(r"^\|[\s:|-]+\|$", chunk[i + 1].strip())
            ):
                flush()

                def cells(row: str) -> list[str]:
                    return [c.strip() for c in row.strip().strip("|").split("|")]

                head = cells(chunk[i])
                i += 2
                rows: list[list[str]] = []
                while i < len(chunk) and chunk[i].strip().startswith("|"):
                    rows.append(cells(chunk[i]))
                    i += 1
                th = "".join(f"<th>{inline(c)}</th>" for c in head)
                body = "".join(
                    "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                    for row in rows
                )
                out.append(
                    '<div class="table-wrap"><table><thead><tr>'
                    + th
                    + "</tr></thead><tbody>"
                    + body
                    + "</tbody></table></div>"
                )
                continue

            # a raw html block (used sparingly, e.g. a note callout)
            if re.match(r"^</?[a-zA-Z][^>]*>", line):
                flush()
                chunk_html: list[str] = []
                while i < len(chunk) and chunk[i].strip():
                    chunk_html.append(chunk[i])
                    i += 1
                out.append("\n".join(chunk_html))
                continue

            buf.append(line)
            i += 1

        flush()
        return "\n".join(out)

    return blocks(lines), headings


def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta: dict[str, str] = {}
    for line in parts[1].strip().splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, parts[2].lstrip("\n")


def parse_tags(value: str | None) -> list[str]:
    if not value:
        return []
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [t.strip().strip('"') for t in value.split(",") if t.strip()]


# --------------------------------------------------------------------------
# content model
# --------------------------------------------------------------------------

SITE = read_json(ROOT / "site.json")
WORK = read_json(CONTENT / "work.json")
TAG_LABELS: dict[str, str] = SITE.get("tagLabels", {})
TAG_GROUPS: dict[str, list[str]] = SITE.get("tagGroups", {})


def tag_label(tag: str) -> str:
    return TAG_LABELS.get(tag, tag.replace("-", " "))


def tag_kind(tag: str) -> str:
    for kind in ("offense", "defense", "field"):
        if tag in TAG_GROUPS.get(kind, []):
            return kind
    return "other"


class Post:
    def __init__(self, path: Path) -> None:
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        self.slug = meta.get("slug") or path.stem
        self.title = meta["title"]
        self.dek = meta.get("dek", "")
        self.date = dt.date.fromisoformat(meta["date"])
        self.updated = (
            dt.date.fromisoformat(meta["updated"]) if meta.get("updated") else None
        )
        self.tags = parse_tags(meta.get("tags"))
        self.draft = meta.get("draft", "false").lower() in {"true", "yes", "1"}
        self.body_md = body
        self.body_html, self.headings = md_to_html(body)
        words = len(re.findall(r"\S+", re.sub(r"<[^>]+>", " ", self.body_html)))
        self.words = words
        self.minutes = max(1, math.ceil(words / 230))
        self.url = f"/analysis/{self.slug}/"


POSTS = sorted(
    (Post(p) for p in sorted((CONTENT / "posts").glob("*.md"))),
    key=lambda p: p.date,
    reverse=True,
)
PUBLISHED = [p for p in POSTS if not p.draft]

class Sheet:
    def __init__(self, path: Path) -> None:
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        self.slug = meta.get("slug") or path.stem
        self.title = meta["title"]
        self.dek = meta.get("dek", "")
        self.area = meta.get("area", "Reference")
        self.date = dt.date.fromisoformat(meta["date"])
        self.updated = (
            dt.date.fromisoformat(meta["updated"]) if meta.get("updated") else self.date
        )
        self.tags = parse_tags(meta.get("tags"))
        self.body_html, self.headings = md_to_html(body)
        words = len(re.findall(r"\S+", re.sub(r"<[^>]+>", " ", self.body_html)))
        self.minutes = max(1, math.ceil(words / 230))
        self.url = f"/ctf-writeups/{self.slug}/"


SHEETS = sorted(
    (Sheet(p) for p in sorted((CONTENT / "cheatsheets").glob("*.md"))),
    key=lambda sheet: sheet.updated,
    reverse=True,
)

for item in WORK:
    body_html, _ = md_to_html(item.get("body", ""))
    # h4 labels repeat across cards on /work/, so they must not carry ids
    body_html = re.sub(r" id=\"[^\"]+\"", "", body_html)
    body_html = re.sub(r'<a class="h-anchor"[^>]*>#</a>', "", body_html)
    item["body_html"] = body_html
    item["anchor"] = f"/research/#{item['slug']}"

TAG_INDEX: dict[str, list[Post]] = {}
for post in PUBLISHED:
    for tag in post.tags:
        TAG_INDEX.setdefault(tag, []).append(post)

TAG_WORK: dict[str, list[dict]] = {}
for item in WORK:
    for tag in item.get("tags", []):
        TAG_WORK.setdefault(tag, []).append(item)

TAG_SHEETS: dict[str, list[Sheet]] = {}
for sheet in SHEETS:
    for tag in sheet.tags:
        TAG_SHEETS.setdefault(tag, []).append(sheet)

ALL_TAGS = sorted(
    set(TAG_INDEX) | set(TAG_WORK) | set(TAG_SHEETS),
    key=lambda t: (
        -(
            len(TAG_INDEX.get(t, []))
            + len(TAG_WORK.get(t, []))
            + len(TAG_SHEETS.get(t, []))
        ),
        tag_label(t).lower(),
    ),
)
POST_TAGS = sorted(
    {t for p in PUBLISHED for t in p.tags}, key=lambda t: tag_label(t).lower()
)


# --------------------------------------------------------------------------
# templates
# --------------------------------------------------------------------------

RAW_RE = re.compile(r"\{\{~\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
TOKEN_RE = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def render(template: str, **values) -> str:
    src = (THEME / template).read_text(encoding="utf-8")

    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key not in values:
            raise KeyError(f"{template}: no value for {key!r}")
        return str(values[key])

    out = RAW_RE.sub(sub, src)
    out = TOKEN_RE.sub(sub, out)
    if "{{" in out or "{%" in out:
        raise ValueError(f"{template}: unresolved template syntax left in output")
    return out


def nav_html(active: str) -> str:
    items = [
        ("home", "Home", "/"),
        ("projects", "Research", "/research/"),
        ("writing", "Analysis", "/analysis/"),
        ("cheatsheets", "CTF Writeups", "/ctf-writeups/"),
        ("others", "Others", "/others/"),
    ]
    parts = []
    for key, label, href in items:
        mods = " nav__link--home" if key == "home" else ""
        if key == active:
            mods += " is-active"
            ari = ' aria-current="page"'
        else:
            ari = ""
        parts.append(f'<a class="nav__link{mods}" href="{href}"{ari}>{label}</a>')
    return "".join(parts)


def tag_links(tags: list[str], limit: int | None = None) -> str:
    shown = tags[:limit] if limit else tags
    out = []
    for tag in shown:
        out.append(
            f'<a class="tag tag--{tag_kind(tag)}" href="/tags/{esc(tag)}/">'
            f"{esc(tag_label(tag))}</a>"
        )
    return f'<div class="tags">{"".join(out)}</div>'


def footer_html() -> str:
    links = SITE["links"]
    cols = [
        (
            "Index",
            [
                ("Research", "/research/"),
                ("Analysis", "/analysis/"),
                ("CTF Writeups", "/ctf-writeups/"),
                ("Tags", "/tags/"),
                ("Others", "/others/"),
                ("About", "/about/"),
                ("Contact", "/contact/"),
            ],
        ),
        (
            "Elsewhere",
            [
                ("GitHub", links["github"]),
                ("LinkedIn", links["linkedin"]),
                ("Hack The Box", links["htb"]),
            ],
        ),
        (
            "Signals",
            [
                ("HackerOne", links["hackerone"]),
                ("Bugcrowd", links["bugcrowd"]),
                ("Email", f"mailto:{SITE['email']}"),
            ],
        ),
    ]
    blocks = []
    for title, items in cols:
        lis = "".join(
            f'<a class="foot-link" href="{esc(href)}">{esc(label)}</a>'
            for label, href in items
        )
        blocks.append(
            f'<div class="foot-col"><h2 class="foot-head">{esc(title)}</h2>{lis}</div>'
        )

    return f"""
<div class="wrap">
  <div class="foot-cta">
    <p class="kicker">Open to work</p>
    <p class="foot-cta__line">Purple team, detection engineering, or application security. If what you build needs both sides of the table, say hello.</p>
    <a class="foot-cta__mail" href="mailto:{esc(SITE['email'])}">{esc(SITE['email'])}</a>
  </div>
  <div class="foot-grid">{''.join(blocks)}</div>
</div>
"""


JSONLD_PERSON = {
    "@context": "https://schema.org",
    "@type": "Person",
    "name": SITE["name"],
    "alternateName": SITE["handle"],
    "jobTitle": SITE["role"],
    "description": SITE["description"],
    "url": SITE["url"],
    "email": f"mailto:{SITE['email']}",
    "address": {
        "@type": "PostalAddress",
        "addressCountry": "EG",
    },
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
        SITE["links"]["htb"],
    ],
}


def jsonld(data) -> str:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("</", "<\\/")


def page(
    *,
    path: str,
    title: str,
    description: str,
    main: str,
    active: str = "",
    og_type: str = "website",
    og_image: str | None = None,
    body_class: str = "",
    ld=None,
) -> str:
    canonical = SITE["url"].rstrip("/") + path
    image = og_image or SITE["url"].rstrip("/") + "/assets/og.png"
    return render(
        "base.html",
        LANG="en",
        TITLE=esc(title),
        DESCRIPTION=esc(description),
        CANONICAL=esc(canonical),
        OG_TYPE=esc(og_type),
        OG_IMAGE=esc(image),
        BODY_CLASS=esc(body_class),
        NAV=nav_html(active),
        MAIN=main,
        FOOTER=footer_html(),
        JSONLD=jsonld(ld or JSONLD_PERSON),
        CSS_HASH=esc(CSS_HASH),
        JS_HASH=esc(JS_HASH),
        YEAR=str(TODAY.year),
    )


# --------------------------------------------------------------------------
# pages
# --------------------------------------------------------------------------


def render_sheet_row(sheet: "Sheet") -> str:
    return render(
        "partial_sheet_row.html",
        AREA=esc(sheet.area),
        TITLE=esc(sheet.title),
        URL=esc(sheet.url),
        DEK=esc(sheet.dek),
        TAGS=tag_links(sheet.tags),
        UPDATED=esc(human_date(sheet.updated)),
    )


def build_home() -> None:
    featured = sorted(
        [w for w in WORK if w.get("featured")], key=lambda w: w.get("order", 99)
    )[:4]

    work_rows = []
    for i, item in enumerate(featured, start=1):
        work_rows.append(
            render(
                "partial_work_row.html",
                IDX=f"{i:02d}",
                TITLE=esc(item["title"]),
                URL=esc(item["anchor"]),
                SUMMARY=esc(item["summary"]),
                META=esc(item["meta"]),
                TAGS=tag_links(item["tags"], limit=4),
            )
        )

    writing_rows = []
    for post in PUBLISHED[:3]:
        writing_rows.append(
            render(
                "partial_post_row.html",
                DATE=esc(human_date(post.date)),
                DATETIME=post.date.isoformat(),
                TITLE=esc(post.title),
                URL=esc(post.url),
                DEK=esc(post.dek),
                TAGS=tag_links(post.tags),
                MINUTES=f"{post.minutes} min",
                DATA_TAGS=esc(" ".join(post.tags)),
            )
        )

    sheet_rows = []
    for sheet in SHEETS[:3]:
        sheet_rows.append(render_sheet_row(sheet))

    main = render(
        "home.html",
        WORK_ROWS="".join(work_rows),
        WRITING_ROWS="".join(writing_rows),
        SHEET_ROWS="".join(sheet_rows),
        POST_COUNT=str(len(PUBLISHED)),
        WORK_COUNT=str(len(WORK)),
        YEAR=str(TODAY.year),
    )
    write(
        OUT / "index.html",
        page(
            path="/",
            title=SITE["sitename"],
            description=SITE["description"],
            main=main,
            active="home",
            body_class="page-home",
        ),
    )


REPOS = [
    ("llm-gateway", "https://github.com/ave-x/llm-gateway", "own"),
    ("skybridge", "https://github.com/ave-x/skybridge", "own"),
    ("daymark", "https://github.com/ave-x/daymark", "own"),
    ("GlexN3t", "https://github.com/ave-x/GlexN3t", "own"),
    ("mavwire", "https://github.com/ave-x/mavwire", "own"),
    ("authz-diff", "https://github.com/ave-x/authz-diff", "own"),
    ("loggap", "https://github.com/ave-x/loggap", "own"),
    ("rulegym", "https://github.com/ave-x/rulegym", "own"),
    ("mcp-scope", "https://github.com/ave-x/mcp-scope", "own"),
]


def link_arrow(url: str, label: str) -> str:
    if not url:
        return ""
    return f'<a class="arrow arrow--quiet" href="{esc(url)}">{esc(label)}</a>'


def build_projects() -> None:
    rows = []
    for i, item in enumerate(sorted(WORK, key=lambda w: w.get("order", 99)), start=1):
        rows.append(
            render(
                "partial_work_card.html",
                IDX=f"{i:02d}",
                TITLE=esc(item["title"]),
                SLUG=esc(item["slug"]),
                SUMMARY=esc(item["summary"]),
                BODY=item["body_html"],
                META=esc(item["meta"]),
                TAGS=tag_links(item["tags"]),
                LINK=link_arrow(item.get("link", ""), item.get("linkLabel", "source")),
            )
        )
    repo_links = "".join(
        f'<a class="repo" href="{esc(url)}" rel="noopener">'
        f'<span class="repo__name">{esc(name)}</span>'
        f'<span class="repo__tag">{esc(tag)}</span></a>'
        for name, url, tag in REPOS
    )
    main = render(
        "projects.html",
        ROWS="".join(rows),
        REPOS=repo_links,
        COUNT=str(len(WORK)),
    )
    write(
        OUT / "research" / "index.html",
        page(
            path="/research/",
            title=f"Research — {SITE['sitename']}",
            description="Purple-team tooling, built and tested: offensive web testing, telemetry auditing, detection-rule unit tests, MCP scope auditing, and drone firmware protocol work.",
            main=main,
            active="projects",
            body_class="page-projects",
        ),
    )


def build_writing() -> None:
    filters = "".join(
        f'<button class="chip" type="button" data-tag="{esc(t)}" aria-pressed="false">'
        f"{esc(tag_label(t))}</button>"
        for t in POST_TAGS
    )
    rows = []
    for post in PUBLISHED:
        rows.append(
            render(
                "partial_post_row.html",
                DATE=esc(human_date(post.date)),
                DATETIME=post.date.isoformat(),
                TITLE=esc(post.title),
                URL=esc(post.url),
                DEK=esc(post.dek),
                TAGS=tag_links(post.tags),
                MINUTES=f"{post.minutes} min",
                DATA_TAGS=esc(" ".join(post.tags)),
            )
        )
    main = render(
        "writing.html",
        ROWS="".join(rows),
        COUNT=str(len(PUBLISHED)),
        FILTERS=filters,
    )
    write(
        OUT / "analysis" / "index.html",
        page(
            path="/analysis/",
            title=f"Analysis — {SITE['sitename']}",
            description="Notes on offensive testing, detection engineering, AI systems and the hardware in between.",
            main=main,
            active="writing",
            body_class="page-writing",
        ),
    )


def toc_html(headings) -> str:
    parts = []
    for lvl, hid, text in headings:
        if lvl != 2:
            continue
        label = re.sub(r"[`*]", "", text)
        parts.append(f'<a class="toc__link toc__link--h{lvl}" href="#{hid}">{esc(label)}</a>')
    if len(parts) < 2:
        return ""
    return (
        '<nav class="toc" aria-label="On this page">'
        f'<p class="toc__head">On this page</p>{"".join(parts)}</nav>'
    )


def build_posts() -> None:
    for idx, post in enumerate(PUBLISHED):
        newer = PUBLISHED[idx - 1] if idx > 0 else None
        older = PUBLISHED[idx + 1] if idx + 1 < len(PUBLISHED) else None

        toc = toc_html(post.headings)

        nav_items = []
        if newer:
            nav_items.append(
                f'<a class="pager__item" href="{newer.url}">'
                f'<span class="pager__dir">Newer</span>'
                f'<span class="pager__title">{esc(newer.title)}</span></a>'
            )
        if older:
            nav_items.append(
                f'<a class="pager__item pager__item--next" href="{older.url}">'
                f'<span class="pager__dir">Older</span>'
                f'<span class="pager__title">{esc(older.title)}</span></a>'
            )

        updated = (
            f'<span class="sep">·</span>updated {human_date(post.updated)}'
            if post.updated
            else ""
        )

        main = render(
            "post.html",
            TITLE=esc(post.title),
            DEK=esc(post.dek),
            DATE=esc(human_date(post.date)),
            DATETIME=post.date.isoformat(),
            UPDATED=updated,
            MINUTES=f"{post.minutes} min",
            TAGS=tag_links(post.tags),
            BODY=post.body_html,
            TOC=toc,
            PAGER="".join(nav_items),
            COVER="",
        )

        ld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": post.title,
            "description": post.dek,
            "datePublished": post.date.isoformat(),
            "dateModified": (post.updated or post.date).isoformat(),
            "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
            "publisher": {"@type": "Person", "name": SITE["name"]},
            "mainEntityOfPage": SITE["url"].rstrip("/") + post.url,
            "keywords": ", ".join(tag_label(t) for t in post.tags),
            "wordCount": post.words,
        }

        write(
            OUT / post.url.strip("/") / "index.html",
            page(
                path=post.url,
                title=f"{post.title} — {SITE['sitename']}",
                description=post.dek,
                main=main,
                active="writing",
                og_type="article",
                body_class="page-post",
                ld=ld,
            ),
        )


def build_cheatsheets() -> None:
    rows = "".join(render_sheet_row(sheet) for sheet in SHEETS)
    main = render("cheatsheets.html", ROWS=rows)
    write(
        OUT / "ctf-writeups" / "index.html",
        page(
            path="/ctf-writeups/",
            title=f"CTF Writeups — {SITE['sitename']}",
            description="Desk references for testing and detection: authorization logging, MCP server review, MAVLink v2 frames.",
            main=main,
            active="cheatsheets",
            body_class="page-cheatsheets",
        ),
    )

    for sheet in SHEETS:
        ld = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": sheet.title,
            "description": sheet.dek,
            "datePublished": sheet.date.isoformat(),
            "dateModified": sheet.updated.isoformat(),
            "author": {"@type": "Person", "name": SITE["name"], "url": SITE["url"]},
            "mainEntityOfPage": SITE["url"].rstrip("/") + sheet.url,
            "keywords": ", ".join(tag_label(t) for t in sheet.tags),
        }
        main = render(
            "cheatsheet.html",
            AREA=esc(sheet.area),
            TITLE=esc(sheet.title),
            DEK=esc(sheet.dek),
            UPDATED=esc(human_date(sheet.updated)),
            MINUTES=str(sheet.minutes),
            TAGS=tag_links(sheet.tags),
            TOC=toc_html(sheet.headings),
            BODY=sheet.body_html,
        )
        write(
            OUT / sheet.url.strip("/") / "index.html",
            page(
                path=sheet.url,
                title=f"{sheet.title} — {SITE['sitename']}",
                description=sheet.dek,
                main=main,
                active="cheatsheets",
                og_type="article",
                body_class="page-sheet",
                ld=ld,
            ),
        )


def build_tags() -> None:
    groups: dict[str, list[str]] = {"offense": [], "defense": [], "field": [], "other": []}
    for tag in ALL_TAGS:
        groups[tag_kind(tag)].append(tag)

    labels = {
        "offense": ("Offense", "attack surfaces and testing"),
        "defense": ("Defense", "detection, response and hardening"),
        "field": ("Field", "hardware, protocols, embedded"),
        "other": ("Other", "everything else"),
    }

    sections = []
    for kind in ("offense", "defense", "field", "other"):
        if not groups[kind]:
            continue
        title, sub = labels[kind]
        items = "".join(
            f'<a class="tagrow" href="/tags/{esc(tag)}/">'
            f'<span class="tagrow__label">{esc(tag_label(tag))}</span>'
            f'<span class="tagrow__count">{len(TAG_INDEX.get(tag, [])) + len(TAG_WORK.get(tag, [])) + len(TAG_SHEETS.get(tag, [])):02d}</span></a>'
            for tag in sorted(groups[kind], key=lambda t: tag_label(t).lower())
        )
        sections.append(
            f'<section class="tag-group tag-group--{kind}"><header><h2>{esc(title)}</h2>'
            f"<p>{esc(sub)}</p></header><div class=\"tagrows\">{items}</div></section>"
        )

    main = render("tags.html", SECTIONS="".join(sections), COUNT=str(len(ALL_TAGS)))
    write(
        OUT / "tags" / "index.html",
        page(
            path="/tags/",
            title=f"Tags — {SITE['sitename']}",
            description="Every tag on the site, sorted into offense, defense and field notes.",
            main=main,
            active="tags",
            body_class="page-tags",
        ),
    )

    for tag in ALL_TAGS:
        posts = TAG_INDEX.get(tag, [])
        projects = TAG_WORK.get(tag, [])
        sheets = TAG_SHEETS.get(tag, [])
        total = len(posts) + len(projects) + len(sheets)

        post_rows = "".join(
            render(
                "partial_post_row.html",
                DATE=esc(human_date(p.date)),
                DATETIME=p.date.isoformat(),
                TITLE=esc(p.title),
                URL=esc(p.url),
                DEK=esc(p.dek),
                TAGS=tag_links(p.tags),
                MINUTES=f"{p.minutes} min",
                DATA_TAGS=esc(" ".join(p.tags)),
            )
            for p in posts
        )

        project_html = ""
        if projects:
            proj_rows = "".join(
                render(
                    "partial_work_row.html",
                    IDX=f"{i:02d}",
                    TITLE=esc(project["title"]),
                    URL=esc(project["anchor"]),
                    SUMMARY=esc(project["summary"]),
                    META=esc(project["meta"]),
                    TAGS=tag_links(project["tags"]),
                )
                for i, project in enumerate(projects, start=1)
            )
            project_html = (
                '<h2 class="tag-sub">Research</h2><div class="list">'
                + proj_rows
                + "</div>"
            )

        sheet_html = ""
        if sheets:
            sheet_rows = "".join(render_sheet_row(sheet) for sheet in sheets)
            sheet_html = (
                '<h2 class="tag-sub">CTF Writeups</h2><div class="list">'
                + sheet_rows
                + "</div>"
            )

        post_html = ""
        if post_rows:
            post_html = (
                '<h2 class="tag-sub">Analysis</h2><div class="list">' + post_rows + "</div>"
            )

        main = render(
            "tag.html",
            TAG=esc(tag_label(tag)),
            COUNT=str(total),
            PROJECTS=project_html,
            SHEETS=sheet_html,
            POSTS=post_html,
        )
        write(
            OUT / "tags" / tag / "index.html",
            page(
                path=f"/tags/{tag}/",
                title=f"{tag_label(tag)} — {SITE['sitename']}",
                description=f"Analysis and research tagged {tag_label(tag)}.",
                main=main,
                active="tags",
            ),
        )


def load_page(name: str) -> tuple[dict, str]:
    meta, body = parse_front_matter(
        (CONTENT / "pages" / f"{name}.md").read_text(encoding="utf-8")
    )
    body_html, _ = md_to_html(body)
    return meta, body_html


WASH_ABOUT = """
<img class="wash wash--one" src="/assets/img/wash-stair.jpg" alt="" loading="lazy" decoding="async">
<img class="wash wash--two" src="/assets/img/wash-store.jpg" alt="" loading="lazy" decoding="async">
"""

FACTS_ABOUT = """
<dl>
  <dt>Based in</dt>
  <dd>Egypt</dd>
  <dt>Focus</dt>
  <dd>Purple team · detection engineering</dd>
  <dt>Platforms</dt>
  <dd>HackerOne, Bugcrowd, Intigriti</dd>
  <dt>Certifications</dt>
  <dd>CRTP, eMAPT — in progress</dd>
  <dt>Languages</dt>
  <dd>Arabic (native), English (C1), German (A1)</dd>
  <dt>Status</dt>
  <dd>Open to security roles</dd>
</dl>
<p class="tiny">Updated 26 nov 2026</p>
"""


def build_about() -> None:
    meta, body_html = load_page("about")
    main = render(
        "page.html",
        KICKER="About",
        TITLE=esc("Abdelrahman Khaled"),
        LEDE="Security engineer working both sides of the table. Two years of testing, a habit of asking what the logs saw.",
        BODY=body_html,
        FACTS=FACTS_ABOUT,
        WASH="",
        GRID_CLASS="page-grid",
    )
    write(
        OUT / "about" / "index.html",
        page(
            path="/about/",
            title=f"About — {SITE['sitename']}",
            description="Abdelrahman Khaled (avex) — purple team security engineer: offensive testing across web, API, Active Directory, Android and AI systems, plus detection engineering.",
            main=main,
            active="about",
            body_class="page-about",
        ),
    )


def build_others() -> None:
    main = render("others.html")
    write(
        OUT / "others" / "index.html",
        page(
            path="/others/",
            title=f"Others — {SITE['sitename']}",
            description="Others — avex.",
            main=main,
            active="others",
            body_class="page-others",
        ),
    )


CONTACTS = [
    ("Hack The Box", SITE["links"]["htb"], "profile, machines, writeups"),
    ("HackerOne", SITE["links"]["hackerone"], "@glex"),
    ("Bugcrowd", SITE["links"]["bugcrowd"], "h/glex"),
    ("LinkedIn", SITE["links"]["linkedin"], "abdelrahmankhaled"),
    ("GitHub", SITE["links"]["github"], "@ave-x"),
]


def build_contact() -> None:
    rows = "".join(
        f'<a class="contact-row" href="{esc(href)}">'
        f'<span class="contact-row__label">{esc(label)}</span>'
        f'<span class="contact-row__handle">{esc(handle)}</span>'
        f'<span class="contact-row__arrow" aria-hidden="true">'
        f'{"→" if href.startswith("/") else "↗"}</span></a>'
        for label, href, handle in CONTACTS
    )
    main = render(
        "contact.html",
        EMAIL=esc(SITE["email"]),
        CONTACT_ROWS=rows,
    )
    write(
        OUT / "contact" / "index.html",
        page(
            path="/contact/",
            title=f"Contact — {SITE['sitename']}",
            description="Email, LinkedIn, GitHub, Hack The Box, HackerOne and Bugcrowd. Open to purple-team, detection and application security work.",
            main=main,
            active="contact",
            body_class="page-contact",
        ),
    )


def build_404() -> None:
    main = render("404.html")
    write(
        OUT / "404.html",
        page(
            path="/404.html",
            title=f"Not found — {SITE['sitename']}",
            description="That page is not here.",
            main=main,
        ),
    )


def build_redirects() -> None:
    redirects = {
        "work": "/research/",
        "work/": "/research/",
        "blog": "/analysis/",
        "blog/hello-world.html": "/analysis/",
        "blog/": "/analysis/",
        "projects": "/research/",
        "projects/": "/research/",
        "writing": "/analysis/",
        "writing/": "/analysis/",
        "cheatsheets": "/ctf-writeups/",
        "cheatsheets/": "/ctf-writeups/",
    }
    for post in PUBLISHED:
        redirects[f"writing/{post.slug}"] = f"/analysis/{post.slug}/"
    for sheet in SHEETS:
        redirects[f"cheatsheets/{sheet.slug}"] = f"/ctf-writeups/{sheet.slug}/"
    for src, dest in redirects.items():
        target = OUT / (src if src.endswith(".html") else src + "/index.html")
        write(
            target,
            render(
                "redirect.html",
                DEST=esc(dest),
                ABSOLUTE=esc(SITE["url"].rstrip("/") + dest),
            ),
        )


def build_feed() -> None:
    entries = []
    for post in PUBLISHED[:50]:
        published = dt.datetime.combine(post.date, dt.time(9, 0), tzinfo=dt.timezone.utc)
        entries.append(
            f"""<item>
  <title>{esc(post.title)}</title>
  <link>{SITE['url'].rstrip('/')}{post.url}</link>
  <guid isPermaLink="true">{SITE['url'].rstrip('/')}{post.url}</guid>
  <pubDate>{format_datetime(published)}</pubDate>
  <description>{esc(post.dek)}</description>
  <content:encoded><![CDATA[{post.body_html}]]></content:encoded>
</item>"""
        )
    feed = f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{esc(SITE['name'])} — analysis</title>
  <link>{SITE['url'].rstrip('/')}/analysis/</link>
  <description>{esc(SITE['description'])}</description>
  <language>en</language>
  <lastBuildDate>{format_datetime(dt.datetime.now(dt.timezone.utc))}</lastBuildDate>
  <atom:link href="{SITE['url'].rstrip('/')}/feed.xml" rel="self" type="application/rss+xml"/>
{''.join(entries)}
</channel>
</rss>
"""
    write(OUT / "feed.xml", feed)


def build_sitemap() -> None:
    urls = [
        ("/", TODAY),
        ("/research/", TODAY),
        ("/analysis/", TODAY),
        ("/ctf-writeups/", TODAY),
        ("/tags/", TODAY),
        ("/others/", TODAY),
        ("/about/", TODAY),
        ("/contact/", TODAY),
    ]
    urls += [(p.url, p.updated or p.date) for p in PUBLISHED]
    urls += [(s.url, s.updated) for s in SHEETS]
    urls += [(f"/tags/{t}/", TODAY) for t in ALL_TAGS]
    body = "".join(
        f"  <url><loc>{SITE['url'].rstrip('/')}{path}</loc>"
        f"<lastmod>{d.isoformat()}</lastmod></url>\n"
        for path, d in urls
    )
    write(
        OUT / "sitemap.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}</urlset>\n",
    )


def build_static_files() -> None:
    write(
        OUT / "robots.txt",
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url'].rstrip('/')}/sitemap.xml\n",
    )
    write(
        OUT / "humans.txt",
        f"""/* TEAM */
  Security engineer: {SITE['name']} ({SITE['handle']})
  Contact: {SITE['email']}
  Location: {SITE['location']}

/* SITE */
  Last update: {TODAY.isoformat()}
  Language: English
  Doctype: HTML5
  Standards: hand-written HTML, CSS, vanilla JavaScript
  Components: none
  Software: python3 build.py
  Photography: undated plates, no stock
""",
    )
    expiry = TODAY.replace(year=TODAY.year + 1)
    write(
        OUT / ".well-known" / "security.txt",
        f"""Contact: mailto:{SITE['email']}
Expires: {expiry.isoformat()}T00:00:00.000Z
Preferred-Languages: en, ar
Canonical: {SITE['url'].rstrip('/')}/.well-known/security.txt
Policy: {SITE['url'].rstrip('/')}/about/#reporting
Hiring: {SITE['url'].rstrip('/')}/contact/
""",
    )
    write(
        OUT / "site.webmanifest",
        json.dumps(
            {
                "name": f"{SITE['name']} — {SITE['sitename']}",
                "short_name": SITE["handle"],
                "description": SITE["description"],
                "start_url": "/",
                "display": "minimal-ui",
                "background_color": "#0a0b0a",
                "theme_color": "#0a0b0a",
                "icons": [
                    {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                    {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
                ],
            },
            indent=2,
        )
        + "\n",
    )
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


def copy_static() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for src in STATIC.rglob("*"):
        if src.is_dir():
            continue
        dest = OUT / src.relative_to(STATIC)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


# --------------------------------------------------------------------------
# link check
# --------------------------------------------------------------------------


def check_links() -> list[str]:
    problems: list[str] = []
    for path in OUT.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        for href in re.findall(r'href="(/[^"#?]*)(?:[#?][^"]*)?"', text):
            if href in {"", "/"}:
                continue
            if href.endswith((".xml", ".txt", ".png", ".svg", ".jpg", ".webmanifest", ".ico")):
                if not (OUT / href.lstrip("/")).exists():
                    problems.append(f"{path.relative_to(OUT)} -> {href} (missing file)")
                continue
            candidate = OUT / href.lstrip("/")
            if not (candidate / "index.html").exists() and not candidate.exists():
                problems.append(f"{path.relative_to(OUT)} -> {href} (missing page)")
    return problems


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

CSS_HASH = ""
JS_HASH = ""


def main() -> int:
    global CSS_HASH, JS_HASH
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true", help="serve site/ after building")
    ap.add_argument("--port", type=int, default=8123)
    args = ap.parse_args()

    copy_static()
    css = OUT / "assets" / "site.css"
    CSS_HASH = fingerprint(css) if css.exists() else "dev"
    js = OUT / "assets" / "site.js"
    JS_HASH = fingerprint(js) if js.exists() else "dev"

    build_home()
    build_projects()
    build_writing()
    build_cheatsheets()
    build_posts()
    build_tags()
    build_about()
    build_others()
    build_contact()
    build_404()
    build_redirects()
    build_feed()
    build_sitemap()
    build_static_files()

    pages = len(list(OUT.rglob("*.html")))
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    problems = check_links()

    print(
        f"built {pages} pages · {len(PUBLISHED)} posts · {len(SHEETS)} cheatsheets · "
        f"{len(WORK)} projects · "
        f"{len(ALL_TAGS)} tags · {size / 1024:.0f} KB"
    )
    if problems:
        print(f"\n{len(problems)} broken internal link(s):", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 1
    print("internal links ok")

    if args.serve:
        import http.server
        import socketserver

        handler = partial(
            http.server.SimpleHTTPRequestHandler, directory=str(OUT)
        )
        with socketserver.TCPServer(("127.0.0.1", args.port), handler) as httpd:
            print(f"serving http://127.0.0.1:{args.port}/")
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
