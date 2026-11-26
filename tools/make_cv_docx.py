#!/usr/bin/env python3
"""Build the editable Word version of the CV with no dependencies.

    python3 tools/make_cv_docx.py --out ../cv/Abdelrahman-Khaled-Purple-Team-CV.docx

A .docx is a zip of OOXML parts, so the file is assembled directly: no
python-docx, no LibreOffice. Content mirrors tools/make_cv.py (the PDF is the
designed artefact; this one is for recruiters and ATS systems that ask for
Word).
"""

from __future__ import annotations

import argparse
import datetime as dt
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

INK = "171717"
SOFT = "3F3F3F"
MUTED = "6D6A63"
RULE = "DED8CB"
AMBER = "7A4A12"
DUSK = "3F5A75"

BODY_PT = 8.9
CONTENT_TWIPS = 9906


class Doc:
    def __init__(self) -> None:
        self.body: list[str] = []
        self.rels: list[tuple[str, str]] = []
        self._rid = 10

    # ---------------------------------------------------------------- helpers
    def link_id(self, url: str) -> str:
        self._rid += 1
        rid = f"rId{self._rid}"
        self.rels.append((rid, url))
        return rid

    def run(
        self,
        text: str,
        *,
        bold: bool = False,
        italic: bool = False,
        size: float | None = None,
        color: str | None = None,
        font: str | None = None,
        spacing: int | None = None,
        caps: bool = False,
        url: str | None = None,
    ) -> str:
        props = []
        if font:
            props.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>')
        if bold:
            props.append("<w:b/>")
        if italic:
            props.append("<w:i/>")
        if caps:
            props.append("<w:caps/>")
        if color:
            props.append(f'<w:color w:val="{color}"/>')
        if spacing:
            props.append(f'<w:spacing w:val="{spacing}"/>')
        if size:
            props.append(f'<w:sz w:val="{int(round(size * 2))}"/>')
        rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
        t = f'<w:t xml:space="preserve">{escape(text)}</w:t>'
        return f"<w:r>{rpr}{t}</w:r>"

    def para(
        self,
        runs: list[str],
        *,
        before: int = 0,
        after: int = 0,
        line: int = 240,
        align: str | None = None,
        ind: tuple[int, int] | None = None,
        border: tuple[int, str, int] | None = None,
        keep_next: bool = False,
    ) -> str:
        ppr = []
        if keep_next:
            ppr.append("<w:keepNext/>")
        if border:
            sz, color, space = border
            ppr.append(
                f'<w:pBdr><w:bottom w:val="single" w:sz="{sz}" '
                f'w:space="{space}" w:color="{color}"/></w:pBdr>'
            )
        ppr.append(
            f'<w:spacing w:before="{before}" w:after="{after}" '
            f'w:line="{line}" w:lineRule="auto"/>'
        )
        if ind:
            ppr.append(f'<w:ind w:left="{ind[0]}" w:hanging="{ind[1]}"/>')
        if align:
            ppr.append(f'<w:jc w:val="{align}"/>')
        ppr.append('<w:rPr><w:sz w:val="18"/></w:rPr>')
        return f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{"".join(runs)}</w:p>'

    def hyperlink_run(self, text: str, url: str, *, bold: bool = False) -> str:
        rid = self.link_id(url)
        return (
            f'<w:hyperlink r:id="{rid}" w:history="1">'
            + self.run(text, size=BODY_PT, color=INK, bold=bold)
            + "</w:hyperlink>"
        )

    def link_para(self, chunks: list[tuple[str, str | None]], **kw) -> str:
        """chunks: (text, url-or-None); links and text in reading order."""
        runs: list[str] = []
        for text, url in chunks:
            if url:
                rid = self.link_id(url)
                runs.append(
                    f'<w:hyperlink r:id="{rid}" w:history="1">'
                    + self.run(text, size=BODY_PT - 0.9, color=INK)
                    + "</w:hyperlink>"
                )
            else:
                runs.append(self.run(text, size=BODY_PT - 0.9, color=SOFT))
        return self.para(runs, **kw)

    # ----------------------------------------------------------------- blocks
    def section(self, title: str) -> None:
        self.body.append(
            self.para(
                [self.run(title.upper(), bold=True, size=7.2, color=AMBER,
                          font="Calibri", spacing=34, caps=True)],
                before=200,
                after=60,
                border=(4, RULE, 3),
                keep_next=True,
            )
        )

    def bullet(self, *runs: str) -> None:
        self.body.append(
            self.para(
                [self.run("—  ", size=BODY_PT, color=AMBER, bold=True), *runs],
                after=40,
                line=252,
                ind=(300, 300),
            )
        )

    # ---------------------------------------------------------------- output
    def document_xml(self) -> str:
        sect = (
            '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="800" w:right="980" w:bottom="700" w:left="980" '
            'w:header="400" w:footer="300" w:gutter="0"/></w:sectPr>'
        )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f"<w:document {W} {R}><w:body>{''.join(self.body)}{sect}</w:body></w:document>"
        )

    def rels_xml(self) -> str:
        items = "".join(
            f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
            f'officeDocument/2006/relationships/hyperlink" Target="{escape(url)}" '
            f'TargetMode="External"/>'
            for rid, url in self.rels
        )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            f"{items}</Relationships>"
        )


def build(out: Path) -> None:
    d = Doc()

    # ------------------------------------------------------------- header
    d.body.append(
        d.para(
            [d.run("Abdelrahman Khaled", font="Cambria", bold=True, size=23, color=INK)],
            after=20,
            line=240,
        )
    )
    d.body.append(
        d.para(
            [d.run("Purple Team Security Engineer  ·  Offensive Testing & Detection Engineering",
                   font="Calibri", bold=True, size=9.2, color=AMBER)],
            after=70,
        )
    )
    d.body.append(
        d.link_para(
            [
                ("Beni Suef, Egypt (remote-friendly)  ·  +20 100 400 62589  ·  ", None),
                ("abdelrahmanomar753@gmail.com", "mailto:abdelrahmanomar753@gmail.com"),
            ],
            after=30,
        )
    )
    d.body.append(
        d.link_para(
            [
                ("ave-x.github.io", "https://ave-x.github.io"),
                ("  ·  ", None),
                ("github.com/ave-x", "https://github.com/ave-x"),
                ("  ·  ", None),
                ("LinkedIn", "https://www.linkedin.com/in/abdelrahmankhaled-738821316"),
                ("  ·  ", None),
                ("Hack The Box", "https://profile.hackthebox.com/profile/019edb3d-0029-736e-ba37-a3f1bbe81604"),
                ("  ·  ", None),
                ("hackerone.com/glex", "https://hackerone.com/glex"),
                ("  ·  ", None),
                ("bugcrowd.com/h/glex", "https://bugcrowd.com/h/glex"),
            ],
            after=110,
            border=(6, INK, 6),
        )
    )

    # ------------------------------------------------------------ summary
    d.body.append(
        d.para(
            [d.run(
                "Purple team security engineer with two years of hands-on offensive testing and a "
                "growing detection practice. Six valid vulnerability reports across HackerOne, Bugcrowd "
                "and Intigriti, including critical-severity findings, with two hall-of-fame "
                "acknowledgements. Works both sides of a finding: reproduces the exploit, then writes "
                "the log evidence and detection that should have caught it. Research spans web, API, "
                "Active Directory, Android and LLM/agent systems.",
                size=BODY_PT, color=INK)],
            before=120,
            line=252,
        )
    )

    # -------------------------------------------------------- competencies
    d.section("Core competencies")

    def competence_column(header: str, color: str, items: list[str]) -> list[str]:
        out = [d.para([d.run(header, bold=True, size=7.2, color=color, spacing=30, caps=True)],
                      after=50)]
        for item in items:
            out.append(
                d.para(
                    [d.run("·  ", size=8.4, color=color),
                     d.run(item, size=8.4, color=SOFT)],
                    after=10,
                    line=240,
                    ind=(200, 200),
                )
            )
        return out

    left = competence_column("OFFENSE", AMBER, [
        "Web application & API testing",
        "Active Directory attacks",
        "Android application testing",
        "LLM & agent security (prompt injection, MCP)",
        "Reconnaissance & OSINT",
        "Proof-of-concept development",
    ])
    right = competence_column("DEFENSE", DUSK, [
        "Detection engineering (Sigma, MITRE ATT&CK)",
        "Log analysis, alert triage & false-positive tuning",
        "Hardening & secure configuration review",
        "Remediation guidance & retesting",
        "Secure design review",
        "Detection notes for every finding",
    ])

    def cell(paras: list[str], width: int, right_pad: int = 0) -> str:
        return (
            f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
            f'<w:tcMar><w:right w:w="{right_pad}" w:type="dxa"/></w:tcMar>'
            f"</w:tcPr>{''.join(paras)}</w:tc>"
        )

    d.body.append(
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
        '<w:tblBorders><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/></w:tblBorders>'
        '<w:tblLayout w:type="fixed"/>'
        '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
        '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        f'<w:tblGrid><w:gridCol w:w="5150"/><w:gridCol w:w="4756"/></w:tblGrid>'
        f"<w:tr>{cell(left, 5150, 260)}{cell(right, 4756)}</w:tr></w:tbl>"
    )

    d.body.append(
        d.para(
            [d.run("Tooling", bold=True, size=BODY_PT - 0.2, color=INK),
             d.run(" — Burp Suite · Nmap · Metasploit · Nuclei · OWASP Top 10 · MITRE ATT&CK · "
                   "Sigma · Sysmon · Git", size=BODY_PT - 0.2, color=SOFT)],
            before=80,
            line=250,
        )
    )

    # ---------------------------------------------------------- experience
    d.section("Experience")
    d.body.append(
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
        '<w:tblBorders><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/></w:tblBorders>'
        '<w:tblLayout w:type="fixed"/>'
        '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
        '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        '<w:tblGrid><w:gridCol w:w="7300"/><w:gridCol w:w="2606"/></w:tblGrid><w:tr>'
        + cell([d.para([d.run("Security Researcher — Offensive Testing & Detection",
                              font="Calibri", bold=True, size=9.6, color=INK)], after=0)], 7300)
        + cell([d.para([d.run("Jan 2024 — present", font="Calibri", size=7.6, color=MUTED)],
                       align="right", after=0)], 2606)
        + "</w:tr></w:tbl>"
    )
    d.body.append(
        d.para([d.run("Independent / Freelance — Beni Suef, Egypt (Remote)",
                      size=BODY_PT - 0.6, color=MUTED)], after=80)
    )

    bullets = [
        ("Filed ", "6 valid, triaged vulnerability reports", " across HackerOne, Bugcrowd and "
         "Intigriti, including critical-severity findings in large-scale production targets."),
        ("Earned ", "hall-of-fame recognition", " for critical findings in InDrive (rider account and "
         "payment data) and a U.S. federal government programme (public-facing federal web assets)."),
        ("Performed end-to-end penetration tests of web applications, APIs and network "
         "infrastructure; surfaced injection, broken access control and authentication flaws mapped "
         "to the OWASP Top 10.", None, None),
        ("Wrote a ", "detection note on every finding", " — the action, the log line it should "
         "produce and the rule that would catch it — so reports can be actioned by the defending "
         "team, not just the developer."),
        ("Mapped lab test activity to ", "MITRE ATT&CK", " and wrote Sigma rules for authentication "
         "and authorization abuse; reviewed log schemas for missing request context."),
        ("Researched ", "LLM prompt-injection", " and agent tooling, and ", "Android", " application "
         "security, producing reproducible proofs-of-concept and remediation guidance adopted by "
         "programme teams."),
    ]
    for b in bullets:
        if b[1] is None:
            d.bullet(d.run(b[0], size=BODY_PT, color=SOFT))
        elif len(b) == 3:
            d.bullet(d.run(b[0], size=BODY_PT, color=SOFT),
                     d.run(b[1], size=BODY_PT, color=INK, bold=True),
                     d.run(b[2], size=BODY_PT, color=SOFT))
        else:
            d.bullet(d.run(b[0], size=BODY_PT, color=SOFT),
                     d.run(b[1], size=BODY_PT, color=INK, bold=True),
                     d.run(b[2], size=BODY_PT, color=SOFT),
                     d.run(b[3], size=BODY_PT, color=INK, bold=True),
                     d.run(b[4], size=BODY_PT, color=SOFT))

    # ------------------------------------------------------------ projects
    d.section("Selected projects")
    projects = [
        ("Offensive Security MCP Server",
         "Forked and rebuilt an open-source MCP server around offensive workflows: typed recon "
         "tools, server-side scope enforcement, hashed artifacts and an audit log of every tool call."),
        ("Penetration Testing Methodology & OWASP Checklist",
         "End-to-end methodology from reconnaissance to reporting, with a structured OWASP Top 10 "
         "checklist, proof-of-concept templates, remediation guidance and a detection note per finding."),
        ("llm-gateway",
         "Self-hosted, OpenAI-compatible gateway (.NET) with per-tenant keys, pre-egress PII "
         "redaction, cost accounting and response caching — zero cloud dependency for the data path."),
        ("skybridge",
         "ESP32 companion computer implementing MAVLink v2 from the specification in C, serving live "
         "flight telemetry over WebSocket for security research."),
        ("daymark",
         "Habit tracker with streaks and a year-long heatmap: ASP.NET Core 8, EF Core/SQLite, JWT "
         "auth and a React + TypeScript SPA, wired by hand with no UI or auth framework."),
    ]
    for name, desc in projects:
        d.body.append(
            d.para(
                [d.run(name + " ", size=BODY_PT - 0.2, color=INK, bold=True),
                 d.run("— " + desc, size=BODY_PT - 0.2, color=SOFT)],
                after=50,
                line=250,
            )
        )

    # -------------------------------------------------------- certifications
    d.section("Certifications")
    for name, org in [
        ("Certified Red Team Professional (CRTP)", "Altered Security"),
        ("eLearnSecurity Mobile Application Penetration Tester (eMAPT)", "INE Security"),
    ]:
        d.bullet(
            d.run(f"{name}, {org} — ", size=BODY_PT, color=SOFT),
            d.run("in progress", size=BODY_PT, color=SOFT, italic=True),
        )

    # ------------------------------------------------------------ education
    d.section("Education")
    d.body.append(
        d.para([d.run("Beni-Suef University — BSc Computer Science and Artificial Intelligence",
                      size=BODY_PT, color=INK, bold=True)], after=10, line=250)
    )
    d.body.append(
        d.para([d.run("Oct 2024 — Sep 2028  ·  GPA 3.1", size=BODY_PT - 0.8, color=MUTED)],
               after=20, line=250)
    )
    d.body.append(
        d.para([d.run("Coursework: data structures & algorithms, computer networks, operating "
                      "systems, databases, artificial intelligence, cybersecurity fundamentals.",
                      size=BODY_PT - 0.2, color=SOFT)], line=250)
    )

    # ---------------------------------------------------- writing + languages
    d.section("Writing & languages")
    d.body.append(
        d.para(
            [d.run("Selected writing at ", size=BODY_PT, color=SOFT),
             d.hyperlink_run("ave-x.github.io/writing", "https://ave-x.github.io/writing/",
                             bold=True),
             d.run(": “What your logs miss when I exploit your app” · “Prompt injection is an "
                   "architecture problem” · “An MCP server for offensive work, and the rules I had "
                   "to write”.", size=BODY_PT, color=SOFT)],
            after=50,
            line=250,
        )
    )
    d.body.append(
        d.para([d.run("Arabic (native)  ·  English (C1 — professional)  ·  German (A1 — beginner)",
                      size=BODY_PT, color=SOFT)], line=250)
    )

    # ----------------------------------------------------------------- write
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            "</Types>",
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            "</Relationships>",
        )
        z.writestr(
            "docProps/core.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            "<dc:title>Abdelrahman Khaled — CV</dc:title>"
            "<dc:creator>Abdelrahman Khaled</dc:creator>"
            "<dc:subject>Purple team security engineer: offensive testing and detection engineering</dc:subject>"
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}</dcterms:created>'
            "</cp:coreProperties>",
        )
        z.writestr(
            "word/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f"<w:styles {W}>"
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Noto Sans" w:cs="Arial"/>'
            '<w:sz w:val="19"/><w:szCs w:val="19"/>'
            "</w:rPr></w:rPrDefault>"
            '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="250" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
            "</w:docDefaults>"
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/><w:qFormat/></w:style>'
            '<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/>'
            f'<w:rPr><w:color w:val="{INK}"/><w:u w:val="single"/></w:rPr></w:style>'
            "</w:styles>",
        )
        z.writestr("word/_rels/document.xml.rels", d.rels_xml())
        z.writestr("word/document.xml", d.document_xml())

    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../cv/Abdelrahman-Khaled-Purple-Team-CV.docx")
    args = ap.parse_args()
    build(Path(args.out).resolve())
