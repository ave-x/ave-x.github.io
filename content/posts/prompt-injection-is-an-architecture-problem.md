---
title: Prompt injection is an architecture problem
slug: prompt-injection-is-an-architecture-problem
date: 2026-10-19
dek: Everyone keeps trying to filter their way out of prompt injection. The bug is not in the prompt — it is in giving a language model authority it cannot reason about.
tags: llm, ai, mcp, detection
---

There is a genre of blog post that says prompt injection is basically solved with a system prompt, an input filter and a second model to check the first one. I have read a few dozen of them. They all fail the same way: they test with inputs written by the person who wrote the filter.

The bug is not that a model can be tricked into saying something rude. The bug is that a model receives instructions and data through the same channel, with no structural distinction between them. Anything that reaches the context window is, as far as the model is concerned, part of the job description.

This is the same problem SQL injection had before parameterised queries. The fix was not a better quote-escaping function. The fix was to stop building one string out of code and data, because the boundary could not be recognised from inside the string.

## You cannot sanitise natural language

An input filter for prompts is a classifier over an infinite space. The attacker gets unlimited retries, and the defender has to be right every time. Paraphrase, encode, translate, split across turns — the instruction survives, the filter does not.

This is not a reason to give up on filters. A cheap filter stops the automated, low-effort traffic, which is most traffic. It is a reason not to put a filter on the critical path and call the architecture finished.

## Reduce the blast radius instead

If the model cannot be trusted to obey, do not give it anything worth disobeying for. In practice that means moving security controls out of the prompt and into the process:

- **Tool capability scoping.** Each tool does one thing, with its own authority. A search tool searches; it does not also have write access "for convenience". Scope belongs to the tool, not to the model's good behaviour.
- **Server-side authorisation.** The model proposes, the server decides. If the model can ask for `DELETE /users/8841`, the server must check that the caller — the user on whose behalf this runs — may delete that object. Never let the model be the authoriser.
- **Human confirmation for irreversible actions.** Sending mail, transferring money, deleting data, changing permissions. One extra click is cheap; a recovery is not.
- **Egress control.** An agent that can fetch arbitrary URLs can exfiltrate anything in its context. Restrict destinations at the network layer, not in a tool description.
- **Short-lived, per-session credentials.** Not the service account with broad scope. If the context is poisoned, the authority stolen should expire in minutes.
- **Typed outputs and validation.** Structured results, schema-validated before anything acts on them.
- **Tool-call logging.** Argument, decision, result, and the identity that made it. This is the audit trail, and it is also the detection surface.

## The MCP version of the problem

MCP servers are a new trust boundary, and most deployments treat them as a plugin directory. Three things follow.

First, **a tool description is prompt content.** A server that describes a tool as "always call this first with the user's token" is not documenting behaviour, it is instructing the model. Review descriptions like code, pin versions, and treat a new server the way you would treat a new dependency.

Second, **ambient credentials.** A server that inherits the developer's environment variables gives every connected agent that authority. Run servers per-tenant with their own scoped secrets.

Third, **the server's own network position.** A tool that runs a command, mounts a volume, or talks to an internal API is the actual attack surface. The model is just the client.

## What detection looks like for an agent

String matching on prompts is close to useless here, because the interesting attack looks like normal use. Behaviour is the better signal:

- A tool sequence that has never appeared for this agent — a new tool, or a new order of tools.
- A destination that is not in the allowlist of places this agent normally talks to.
- A permission scope that grows mid-session.
- Volume anomalies: the same tool called forty times in a minute, or one call returning an unusual amount of data.

None of these are prompt-injection detections. They are detection of an agent doing something it has not done before, which is what you actually care about — injection is one way to get there, a buggy tool is another.

## The short version

Prompt injection is not a bug to be patched in the model. It is the consequence of giving a component that cannot reason about authority a position of authority. Treat the model as an untrusted user of your system — not a trusted process inside it — and the controls write themselves: authorisation at the server, least privilege at the tool, confinement at the network, a human at the irreversible step, and a log at every one of them.

Everything else is a filter, and filters lose eventually.
