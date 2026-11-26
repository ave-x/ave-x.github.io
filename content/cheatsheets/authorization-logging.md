---
title: Authorization logging checklist
slug: authorization-logging
area: Detection
date: 2026-11-20
updated: 2026-11-20
dek: The fields I want before I file an authorization finding — and the ones that are almost always missing.
tags: detection, logging, web
---

Every request crosses a decision. If that decision is not written down at the moment it is made, the only way to investigate it later is to reconstruct the story from a database backup. This is the list I walk through when an application wants to know whether it could see me.

## Fields per decision

| field | value | why |
| --- | --- | --- |
| `actor` | user or service identity | the who; not the session id alone |
| `action` | verb + resource type | `invoice.read`, not `GET` |
| `object` | typed id | `invoice:8841`, with its owner |
| `owner` | tenant / subject id | the field that makes IDOR visible |
| `decision` | allow / deny | both paths, same event shape |
| `reason` | policy name | which rule fired, not "denied" |
| `request_id` | correlation id | must also exist in proxy and DB logs |

## The test

- Can I answer *who read invoice 8841* from logs alone, without the application database?
- Does a denied request produce a record with the same fields as an allowed one?
- Does the record exist at the time of the request, or is it derived later by a pipeline?
- If the object id is swapped for another tenant's, does any field in the record change?

## Alert shapes that survive

- One actor reading many objects it does not own, in a short window.
- A spike in denials with the same reason code from one actor.
- First-seen action for an actor that has a stable baseline.
- A request id that reaches the application but never reaches the data layer — that is a bypass, not a log gap.

## What to keep

Raw events for thirty days, aggregates for ninety, and the schema documented next to the code that emits it. A log line nobody can parse is storage, not telemetry.
