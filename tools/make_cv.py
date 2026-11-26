#!/usr/bin/env python3
"""Build the CV PDF (and print a plain-text outline) with reportlab.

    python3 tools/make_cv.py --out ../cv/Abdelrahman-Khaled-Purple-Team-CV.pdf

Typography: Liberation Serif for the name, Liberation Sans for the body,
Liberation Mono for dates and metadata. A4, one column, two small accent
colours borrowed from the site (sodium amber for offense, dusk blue for
defense). Everything is real text, so the PDF stays selectable and parsable.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_DIR = Path("/usr/share/fonts/liberation-sans-fonts")
SERIF_DIR = Path("/usr/share/fonts/liberation-serif-fonts")
MONO_DIR = Path("/usr/share/fonts/liberation-mono-fonts")

for name, path in {
    "Sans": FONT_DIR / "LiberationSans-Regular.ttf",
    "Sans-Bold": FONT_DIR / "LiberationSans-Bold.ttf",
    "Sans-Italic": FONT_DIR / "LiberationSans-Italic.ttf",
    "Sans-BoldItalic": FONT_DIR / "LiberationSans-BoldItalic.ttf",
    "Serif-Bold": SERIF_DIR / "LiberationSerif-Bold.ttf",
    "Serif": SERIF_DIR / "LiberationSerif-Regular.ttf",
    "Mono": MONO_DIR / "LiberationMono-Regular.ttf",
    "Mono-Bold": MONO_DIR / "LiberationMono-Bold.ttf",
}.items():
    pdfmetrics.registerFont(TTFont(name, str(path)))

INK = colors.HexColor("#171717")
SOFT = colors.HexColor("#3f3f3f")
MUTED = colors.HexColor("#6d6a63")
RULE = colors.HexColor("#ded8cb")
AMBER = colors.HexColor("#7a4a12")
DUSK = colors.HexColor("#3f5a75")

PAGE_W, PAGE_H = A4
MARGIN_X = 40
MARGIN_TOP = 34
MARGIN_BOTTOM = 30
CONTENT_W = PAGE_W - 2 * MARGIN_X

# --------------------------------------------------------------------- text
NAME = "Abdelrahman Khaled"
ROLE = "Purple Team Security Engineer  ·  Offensive Testing &amp; Detection Engineering"
CONTACT = (
    "Beni Suef, Egypt (remote-friendly)  ·  +20 100 400 62589  ·  "
    '<link href="mailto:abdelrahmanomar753@gmail.com" color="#171717">abdelrahmanomar753@gmail.com</link>'
)
LINKS = (
    '<link href="https://ave-x.github.io" color="#171717">ave-x.github.io</link>  ·  '
    '<link href="https://github.com/ave-x" color="#171717">github.com/ave-x</link>  ·  '
    '<link href="https://www.linkedin.com/in/abdelrahmankhaled-738821316" color="#171717">LinkedIn</link>  ·  '
    '<link href="https://profile.hackthebox.com/profile/019edb3d-0029-736e-ba37-a3f1bbe81604" color="#171717">Hack The Box</link>  ·  '
    '<link href="https://hackerone.com/glex" color="#171717">hackerone.com/glex</link>  ·  '
    '<link href="https://bugcrowd.com/h/glex" color="#171717">bugcrowd.com/h/glex</link>'
)

SUMMARY = (
    "Purple team security engineer with two years of hands-on offensive testing and a growing "
    "detection practice. Six valid vulnerability reports across HackerOne, Bugcrowd and Intigriti, "
    "including critical-severity findings, with two hall-of-fame acknowledgements. Works both sides "
    "of a finding: reproduces the exploit, then writes the log evidence and detection that should "
    "have caught it. Research spans web, API, Active Directory, Android and LLM/agent systems."
)

OFFENSE = [
    "Web application &amp; API testing",
    "Active Directory attacks",
    "Android application testing",
    "LLM &amp; agent security (prompt injection, MCP)",
    "Reconnaissance &amp; OSINT",
    "Proof-of-concept development",
]

DEFENSE = [
    "Detection engineering (Sigma, MITRE ATT&amp;CK)",
    "Log analysis, alert triage &amp; false-positive tuning",
    "Hardening &amp; secure configuration review",
    "Remediation guidance &amp; retesting",
    "Secure design review",
    "Detection notes for every finding",
]

EXPERIENCE = [
    (
        "Security Researcher — Offensive Testing &amp; Detection",
        "Independent / Freelance",
        "Beni Suef, Egypt (Remote)",
        "Jan 2024 — present",
        [
            "Filed <b>6 valid, triaged vulnerability reports</b> across HackerOne, Bugcrowd and Intigriti, "
            "including critical-severity findings in large-scale production targets.",
            "Earned <b>hall-of-fame recognition</b> for critical findings in InDrive (rider account and "
            "payment data) and a U.S. federal government programme (public-facing federal web assets).",
            "Performed end-to-end penetration tests of web applications, APIs and network infrastructure; "
            "surfaced injection, broken access control and authentication flaws mapped to the OWASP Top 10.",
            "Wrote a <b>detection note on every finding</b> — the action, the log line it should produce "
            "and the rule that would catch it — so reports can be actioned by the defending team, not just the developer.",
            "Mapped lab test activity to <b>MITRE ATT&amp;CK</b> and wrote Sigma rules for authentication "
            "and authorization abuse; reviewed log schemas for missing request context.",
            "Researched <b>LLM prompt-injection</b> and agent tooling, and <b>Android</b> application "
            "security, producing reproducible proofs-of-concept and remediation guidance adopted by programme teams.",
        ],
    )
]

PROJECTS = [
    (
        "Offensive Security MCP Server",
        "Forked and rebuilt an open-source MCP server around offensive workflows: typed recon tools, "
        "server-side scope enforcement, hashed artifacts and an audit log of every tool call.",
    ),
    (
        "Penetration Testing Methodology &amp; OWASP Checklist",
        "End-to-end methodology from reconnaissance to reporting, with a structured OWASP Top 10 checklist, "
        "proof-of-concept templates, remediation guidance and a detection note per finding.",
    ),
    (
        "llm-gateway",
        "Self-hosted, OpenAI-compatible gateway (.NET) with per-tenant keys, pre-egress PII redaction, "
        "cost accounting and response caching — zero cloud dependency for the data path.",
    ),
    (
        "skybridge",
        "ESP32 companion computer implementing MAVLink v2 from the specification in C, serving live "
        "flight telemetry over WebSocket for security research.",
    ),
    (
        "daymark",
        "Habit tracker with streaks and a year-long heatmap: ASP.NET Core 8, EF Core/SQLite, JWT auth "
        "and a React + TypeScript SPA, wired by hand with no UI or auth framework.",
    ),
]

CERTS = [
    ("Certified Red Team Professional (CRTP)", "Altered Security", "in progress"),
    ("eLearnSecurity Mobile Application Penetration Tester (eMAPT)", "INE Security", "in progress"),
]

EDUCATION = (
    "<b>Beni-Suef University</b> — BSc Computer Science and Artificial Intelligence",
    "Oct 2024 — Sep 2028  ·  GPA 3.1",
    "Coursework: data structures &amp; algorithms, computer networks, operating systems, databases, "
    "artificial intelligence, cybersecurity fundamentals.",
)

WRITING = (
    'Selected writing at <link href="https://ave-x.github.io/writing/" color="#171717"><b>ave-x.github.io/writing</b></link>: '
    "“What your logs miss when I exploit your app” · “Prompt injection is an architecture problem” · "
    "“An MCP server for offensive work, and the rules I had to write”."
)

LANGUAGES = "Arabic (native)  ·  English (C1 — professional)  ·  German (A1 — beginner)"

TOOLING = (
    "<b>Tooling</b> — Burp Suite · Nmap · Metasploit · Nuclei · OWASP Top 10 · "
    "MITRE ATT&amp;CK · Sigma · Sysmon · Git"
)

# ------------------------------------------------------------------- styles
S = {
    "name": ParagraphStyle(
        "name", fontName="Serif-Bold", fontSize=25, leading=27, textColor=INK, spaceAfter=2
    ),
    "role": ParagraphStyle(
        "role", fontName="Sans-Bold", fontSize=9.2, leading=12, textColor=AMBER, spaceAfter=5
    ),
    "contact": ParagraphStyle(
        "contact", fontName="Sans", fontSize=7.7, leading=10.6, textColor=SOFT
    ),
    "summary": ParagraphStyle(
        "summary", fontName="Sans", fontSize=8.9, leading=12.1, textColor=INK, alignment=TA_LEFT
    ),
    "h2": ParagraphStyle(
        "h2",
        fontName="Sans-Bold",
        fontSize=7.5,
        leading=9,
        textColor=AMBER,
        spaceBefore=0,
        spaceAfter=0,
        charSpace=1.5,
    ),
    "body": ParagraphStyle("body", fontName="Sans", fontSize=8.9, leading=11.9, textColor=SOFT),
    "bullet": ParagraphStyle(
        "bullet",
        fontName="Sans",
        fontSize=8.9,
        leading=11.4,
        textColor=SOFT,
        leftIndent=11,
        bulletIndent=1,
        bulletFontName="Sans",
        bulletFontSize=8.9,
        bulletColor=AMBER,
        spaceBefore=0,
        spaceAfter=1.1,
    ),
    "job": ParagraphStyle("job", fontName="Sans-Bold", fontSize=9.6, leading=12, textColor=INK),
    "jobmeta": ParagraphStyle(
        "jobmeta", fontName="Sans", fontSize=8.2, leading=11, textColor=MUTED
    ),
    "date": ParagraphStyle(
        "date", fontName="Mono", fontSize=7.1, leading=10, textColor=MUTED, alignment=TA_RIGHT
    ),
    "colhead": ParagraphStyle(
        "colhead", fontName="Sans-Bold", fontSize=7, leading=9, charSpace=1.2, textColor=AMBER
    ),
    "colhead2": ParagraphStyle(
        "colhead2", fontName="Sans-Bold", fontSize=7, leading=9, charSpace=1.2, textColor=DUSK
    ),
    "colitem": ParagraphStyle(
        "colitem",
        fontName="Sans",
        fontSize=8.3,
        leading=11.3,
        textColor=SOFT,
        leftIndent=9,
        bulletIndent=0,
        bulletFontName="Sans",
        bulletFontSize=8.3,
        bulletColor=AMBER,
    ),
    "colitem2": ParagraphStyle(
        "colitem2",
        fontName="Sans",
        fontSize=8.3,
        leading=11.3,
        textColor=SOFT,
        leftIndent=9,
        bulletIndent=0,
        bulletFontName="Sans",
        bulletFontSize=8.3,
        bulletColor=DUSK,
    ),
    "proj": ParagraphStyle(
        "proj", fontName="Sans", fontSize=8.75, leading=11.3, textColor=SOFT, spaceAfter=0.9
    ),
    "cert": ParagraphStyle(
        "cert",
        fontName="Sans",
        fontSize=8.7,
        leading=11.5,
        textColor=SOFT,
        leftIndent=9,
        bulletIndent=0,
        bulletFontName="Sans",
        bulletFontSize=8.5,
        bulletColor=AMBER,
    ),
    "footer": ParagraphStyle(
        "footer", fontName="Mono", fontSize=6.6, leading=8, textColor=MUTED
    ),
}


class Rule(Flowable):
    """A hairline that also carries the section label."""

    def __init__(self, color=RULE, thickness=0.6, space=0):
        super().__init__()
        self.color = color
        self.thickness = thickness
        self.space = space
        self.height = thickness + space

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, self.space, CONTENT_W, self.space)


def section(title: str, after: float = 4) -> list:
    return [
        Spacer(1, 8.2),
        Paragraph(title.upper(), S["h2"]),
        Spacer(1, 2.2),
        Rule(),
        Spacer(1, after),
    ]


def bullet(text: str, style: str = "bullet") -> Paragraph:
    return Paragraph(text, S[style], bulletText="—")


def build(out: Path) -> None:
    doc = BaseDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="Abdelrahman Khaled — CV",
        author="Abdelrahman Khaled",
        subject="Purple team security engineer: offensive testing and detection engineering",
        keywords="purple team, security engineer, penetration testing, detection engineering, application security",
    )

    frame = Frame(
        MARGIN_X,
        MARGIN_BOTTOM,
        CONTENT_W,
        PAGE_H - MARGIN_TOP - MARGIN_BOTTOM,
        id="body",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    def footer(canv, _doc):
        canv.saveState()
        canv.setFont("Mono", 6.6)
        canv.setFillColor(MUTED)
        canv.drawString(MARGIN_X, 16, "Abdelrahman Khaled — purple team security engineer")
        canv.drawRightString(PAGE_W - MARGIN_X, 16, f"{canv.getPageNumber()}")
        canv.restoreState()

    doc.addPageTemplates([PageTemplate(id="cv", frames=[frame], onPage=footer)])

    story = []
    story.append(Paragraph(NAME, S["name"]))
    story.append(Paragraph(ROLE, S["role"]))
    story.append(Paragraph(CONTACT, S["contact"]))
    story.append(Paragraph(LINKS, S["contact"]))
    story.append(Spacer(1, 3))
    story.append(Rule(colors.HexColor("#171717"), 1.1))
    story.append(Spacer(1, 7))
    story.append(Paragraph(SUMMARY, S["summary"]))

    story += section("Core competencies", after=5)

    off = [Paragraph("OFFENSE", S["colhead"]), Spacer(1, 2.5)]
    off += [Paragraph(item, S["colitem"], bulletText="·") for item in OFFENSE]
    dfn = [Paragraph("DEFENSE", S["colhead2"]), Spacer(1, 2.5)]
    dfn += [Paragraph(item, S["colitem2"], bulletText="·") for item in DEFENSE]

    comp = Table([[off, dfn]], colWidths=[CONTENT_W * 0.52, CONTENT_W * 0.48])
    comp.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, 0), 14),
                ("RIGHTPADDING", (1, 0), (1, 0), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(comp)
    story.append(Spacer(1, 5))
    story.append(Paragraph(TOOLING, S["body"]))

    story += section("Experience", after=5)
    for title, org, place, dates, bullets in EXPERIENCE:
        head = Table(
            [[Paragraph(f"{title}", S["job"]), Paragraph(dates, S["date"])]],
            colWidths=[CONTENT_W * 0.74, CONTENT_W * 0.26],
        )
        head.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                    ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ]
            )
        )
        block = [head, Paragraph(f"{org} — {place}", S["jobmeta"]), Spacer(1, 3)]
        block += [bullet(b) for b in bullets]
        story.append(KeepTogether(block))

    story += section("Selected projects", after=4.5)
    for name, desc in PROJECTS:
        story.append(
            Paragraph(f"<b>{name}</b> — {desc}", S["proj"])
        )

    story += section("Certifications", after=4.5)
    for name, org, status in CERTS:
        story.append(Paragraph(f"{name}, {org} — <i>{status}</i>", S["cert"], bulletText="·"))

    story += section("Education", after=4.5)
    story.append(Paragraph(EDUCATION[0], S["body"]))
    story.append(Paragraph(EDUCATION[1], S["jobmeta"]))
    story.append(Paragraph(EDUCATION[2], S["body"]))

    story += section("Writing &amp; languages", after=4.5)
    story.append(Paragraph(WRITING, S["body"]))
    story.append(Spacer(1, 2))
    story.append(Paragraph(LANGUAGES, S["body"]))

    doc.build(story)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../cv/Abdelrahman-Khaled-Purple-Team-CV.pdf")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    build(out)
