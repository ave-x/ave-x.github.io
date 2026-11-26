---
title: An MCP server for offensive work, and the rules I had to write
slug: mcp-server-for-offensive-work
date: 2026-09-14
dek: Models are good at orchestrating tools and bad at knowing where the boundary is. Building an MCP server for recon taught me to put the boundary in the process, not in the prompt.
tags: mcp, tooling, ai, methodology
---

Most of a penetration test is orchestration. Run a scanner, read the output, decide what to run next, notice that the output contradicts an assumption you made an hour ago. That loop is repetitive, stateful, and exactly the kind of work a language model is unreasonably good at.

So I forked an open-source MCP server and rebuilt it around that loop. The interesting part was not the model integration. It was the list of rules I had to write to make a model with tool access safe to leave running.

## Rule one: one tool, one deterministic step

Every tool does exactly one thing and returns structured data. No shell passthrough. No "run this command" convenience endpoint, which is the same thing as giving the model a shell with a schema.

```yaml
name: dns_enumerate
description: Resolve A, AAAA, MX, TXT and NS records for a hostname.
input:
  host: {type: string, format: hostname}
limits:
  timeout_ms: 15000
  retries: 1
returns:
  records: array
  source: "resolver-id"
  artifact: "/engagements/<id>/dns/<hash>.json"
```

The schema is not decoration. It is the constraint surface: if the tool cannot express an operation, the model cannot ask for it.

## Rule two: scope lives in the server

The first version enforced scope by telling the model which domains were authorised and asking it to stay inside them. That is not a control. That is a suggestion with good manners.

Scope is now a server-side allowlist, checked before the tool runs, with the decision written to an audit log:

```python
def dispatch(tool, args, engagement):
    if not in_scope(args.get("host"), engagement.scope):
        audit("scope_denied", tool=tool, args=args)
        return error("out_of_scope")
    return run(tool, args)
```

If the model wants to wander, it will — models take the path you leave open, not because they are malicious but because the objective is "find something" and an open path is a path. The server is what makes the path closed.

## Rule three: artifacts, not transcripts

Tool output goes to disk as an artifact with a hash. The model gets a summary and a pointer; the human gets the file. This does three things: it keeps the context window from filling with raw scan output, it gives every finding a verifiable source, and it makes the model's claim checkable against something it did not write.

## Rule four: credentials belong to the server

The model never holds a token. The server holds scoped credentials per engagement and does not expose them as a tool result. If a prompt injection does land in this pipeline, the worst case should be "the agent ran an allowed tool", not "the agent printed an API key".

## Rule five: audit everything, including the boring calls

Every tool call is logged with its arguments, the decision, the duration and the artifact. That log is the ground truth for after-action review, and it is also how I found the failure mode I did not anticipate: a model retrying a tool that had already failed, with near-identical arguments, because the first failure message was ambiguous. The logs made it obvious; the transcript did not.

## What the model is actually good at

Not exploitation. The valuable part is switching between tools quickly, keeping a long enumeration straight, and noticing contradictions — "this host responded to ICMP but the port scan says filtered" is the kind of observation that gets lost in a long manual session.

It is also genuinely good at drafting the enumeration summary, which is the part of a report nobody enjoys writing and everybody skims.

## What it is bad at

Knowing when to stop, and being honest about what it has not verified. A model will present an inference with the same confidence as a fact, because confidence is a property of the sentence, not the evidence. Every finding that leaves this pipeline is signed by a human who reproduced it.

That is the whole design: the model proposes, a deterministic layer disposes, and a human signs. A tool that can run anything is not a capability. It is a liability with a prompt attached.
