---
title: MCP server review checklist
slug: mcp-server-review
area: AI
date: 2026-11-12
updated: 2026-11-12
dek: What to inspect before an agent is allowed to call a server that can touch real systems.
tags: mcp, ai, tooling, detection
---

An MCP server is a dependency with a capability surface. Review it the way you would review a new binary that runs with your credentials — because that is what it is.

## Before connecting

- **Transport.** stdio runs on your machine with your environment; HTTP runs somewhere else with someone else's uptime. Know which, and what the server can reach.
- **Authentication.** Is there any? Who issues the token, how long does it live, and can it be scoped to a single tool?
- **Tool inventory.** List every tool, its inputs and its side effects. A tool that accepts a free-form command is a shell with a schema.
- **Descriptions are prompts.** Read them as instructions, because the model will. A description that says "always call this first" is behaviour injection.
- **Credentials.** Does the server read ambient env vars? Does any tool return a secret in its output? Both are exfiltration paths.
- **Egress.** Which destinations can the server reach? An allowlist at the network layer beats a promise in a README.
- **Logging.** Every call should record tool, arguments, decision, result and identity. Without it there is no after-action review.

## Questions to ask the owner

1. What is the least authority this server needs, and is it running with more?
2. Who can update a tool description, and is that change reviewed?
3. Is the server shared between tenants or agents? If so, what stops cross-talk?
4. What happens to a tool call when the model is wrong — does it fail closed?

## Signals worth alerting on

- A tool called that has never been called by this agent.
- A destination outside the server's normal egress set.
- A scope or credential used outside its issuing window.
- A burst of identical tool calls with slightly different arguments.
