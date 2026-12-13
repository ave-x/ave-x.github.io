---
title: Abdelrahman Khaled
---

I'm Abdelrahman Khaled — **ave-x** on the wire. I test systems the way an adversary would, and then I help the people who own them see what I did.

I started hunting bugs in 2024 on HackerOne, Bugcrowd and Intigriti. Six of my reports were confirmed and fixed, including critical-severity issues in production systems, and two earned hall-of-fame recognition — a ride-hailing platform and a U.S. federal programme. I am still early in this work, and I would rather say that plainly than write a page that pretends otherwise.

## How I work

I keep the same five steps whether the target is a web application, a domain controller, an Android build or an agent with tool access:

1. **Map what the system trusts.** Not the feature list — the assumptions. Every request crosses a boundary where somebody decided to believe something.
2. **Pick one objective.** "Get the invoice that belongs to another user" is a testable goal; "check for IDOR" is a mood.
3. **Test the assumption, not the feature.** Features are usually implemented carefully. Assumptions are usually inherited from a tutorial.
4. **Prove it with the smallest path.** One request is better than a chain. A chain is better than a screenshot of a UI.
5. **Hand it over with the detection note.** What should this have looked like in the logs, and what would have caught it.

## Why both sides

I got tired of writing findings that ended in a queue. The interesting question is not "is it vulnerable" — it usually is — but "would anyone have noticed". Once I started asking that, my reports got shorter, my recommendations got more specific, and I started reading detection rules the same way I read exploit code: looking for the assumption.

Purple team is the honest label for that. It is not a compromise between offense and defense; it is the only position where the finding and the fix meet in the same document.

## Timeline

- **2024** — first valid reports on HackerOne and Bugcrowd, hunting independently across web, API and network targets.
- **2025** — tools built to make the loop faster and safer: an MCP server for offensive workflows, a self-hosted LLM gateway, a MAVLink companion computer, and a testing methodology with remediation and detection notes.
- **2026** — focus on the defensive half: detection engineering, log pipelines, and putting a detection note on every finding I write. CRTP and eMAPT in progress.

## Certifications

- **CRTP** — Certified Red Team Professional (Altered Security) — in progress.
- **eMAPT** — eLearnSecurity Mobile Application Penetration Tester (INE Security) — in progress.

## Education

**Beni-Suef University** — BSc Computer Science and Artificial Intelligence, October 2024 – September 2028. Coursework in data structures and algorithms, computer networks, operating systems, database systems, artificial intelligence and cybersecurity fundamentals. GPA 3.1.

## Reporting

If you are reporting a vulnerability in something I run, email [abdelrahmanomar753@gmail.com](mailto:abdelrahmanomar753@gmail.com) with a subject starting with `[security]`. I acknowledge within two working days, and I will tell you whether it is in scope and what I intend to do — including "nothing", if that is the honest answer.

The same address is the right place to send a scope, a contract, or a question about an assessment. I do not test systems without written authorisation: a signed scope, a programme policy, or an explicit written go-ahead.

If you want to judge the work rather than the page, start with [What your logs miss](/analysis/what-your-logs-miss/) or read the [code](https://github.com/ave-x).
