---
title: What your logs miss when I exploit your app
slug: what-your-logs-miss
date: 2026-11-26
dek: I break applications for a living, and I read the logs afterwards. These are the gaps that come up in almost every engagement — and the cheap changes that close them.
tags: detection, logging, web, owasp
---

I have a quiet opinion about penetration test reports: the findings are the least useful part. By the time the report lands, the vulnerable line is usually obvious to whoever owns the code. What is not obvious is the question underneath the finding — *would we have noticed?*

I ask that question on every engagement. Not because logging is my job, but because it changes what I write. A finding with a detection note is a fix. A finding without one is a deadline.

## Start from the sending side

Detection work usually begins with a log source and asks what can be alerted on. An attacker begins with an objective and asks what has to be sent. Those two questions produce different lists, and the attacker's list is shorter.

When I want to know whether an application can see me, I check three things in order: where authentication is decided, where authorization is decided, and where data leaves the process. Every request I send crosses at least one of them. If none of the three produces a record at request time, the application is only observable after the fact, by inference — which means someone reconstructs the story from a database backup, days later.

## The four gaps I keep meeting

### 1. The authorization decision is not recorded

Applications log *that* a request happened, not *why* it was allowed. Framework access logs show a status code and a path. They do not show the subject, the object, and the policy that connected them.

This is the gap that matters most, because the modern bug class — IDOR, broken object-level authorization, tenant escape — looks exactly like normal traffic from the outside. A `200` on `/api/invoices/8841` is indistinguishable from a `200` on `/api/invoices/8842` unless you log which object was requested and which tenant owns it.

What I want, per decision:

```json
{"ts":"2026-11-26T01:14:07Z","request_id":"a91c7f",
 "actor":"u_2291","action":"invoice.read","object":"invoice:8841",
 "object_owner":"u_5510","decision":"allow","reason":"role:finance"}
```

Three words in that line do the work: `actor`, `object`, `decision`. If you log those three and nothing else, you can detect object-level authorization abuse by looking for actors reading objects they do not own. That is a correlation, not a rule someone has to imagine in advance.

### 2. Request bodies are truncated at the interesting byte

Most stacks keep a URL, a status, a user agent and maybe a body hash. The payload that mattered — the JSON field with the weird type, the multipart filename, the header with the injection — is gone before it reaches storage.

You do not need every body. You need the ones that deviate: a body that fails validation, a request that gets a 4xx from a parser but a 2xx later, a parameter name that has never been seen on this endpoint before. Sample normal traffic, keep anomalous traffic whole.

### 3. Success is logged, failure is not

Failed logins are counted because compliance asked. Failed *authorization* checks, failed parser validations and rate-limit rejections usually are not. That inverts the useful ratio: in an attack, failures are the signal and successes are the confirmation.

A useful default is to log every denial with the reason code, at the same place the allow is logged — one decision, one event, either way.

### 4. Nothing outside the web tier

The interesting moments in a web exploit are rarely in the request. They are the outbound connection to an internal host, the DNS lookup for a name that should not resolve, the child process that runs for four hundred milliseconds, the file written to a temp directory and executed.

If your only telemetry is the reverse proxy, you can prove what came in. You cannot say what it did.

## What good looks like

I am sceptical of long detection catalogues, because they rot. What survives contact with a real incident is small:

- **One event per decision.** Authentication, authorization, data export. Written at the point of decision, not reconstructed by a log parser later.
- **A request id that crosses every layer.** Proxy, application, database, worker. Without it, correlation is guesswork with a time window.
- **Raw events kept long enough.** Thirty days is common; thirty days is often not enough for the report that arrives in week five. Thirty days of raw plus ninety of aggregates is a reasonable compromise.
- **Alerts that name an action, not a product.** "Reads invoice objects not owned by the caller" is testable. "Suspicious API activity" is not.

## Test it with your own findings

The cheapest detection test I know is to replay your last pentest from the defender's side. Take each finding, ask what telemetry it produced, and check whether the answer is a log line you can point at.

If it is not, you have two findings instead of one. The second one is usually the more expensive of the two — and it is the one that keeps the first from coming back through a different door.
