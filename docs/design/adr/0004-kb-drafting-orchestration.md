# 0004: Knowledge-Base drafting is orchestrated by the host, not the server

| Field      | Value |
| ---------- | ----- |
| Status     | Accepted |
| Date       | 2026-12-12 |
| Decided by | Dariusz Luber |
| Scope      | How `mds-mcp-teams` drafts responses using a Knowledge Base |

## Context

The requirement: "use another MCP to check the Knowledge Base and draft
responses — not sent to Teams, just returned to the user — and those could
contain already links to docs, repos, and so on."

The question is how one MCP server "uses" another.

## Decision

**MCP servers do not call each other.** An MCP server exposes tools to a **host
agent**; the host agent is the orchestrator. So:

- `mds-mcp-teams` exposes `draft_response`, which **accepts** knowledge excerpts
  via a `knowledge_context` parameter (a list of `{title, url, note}`) and
  returns a **reply package**: thread context, what is asked, the user's goal,
  the knowledge links, and a draft outline.
- The **host agent** does the KB lookup — it calls another MCP (e.g.
  `mds-mcp-confluence`) — then passes the results into `draft_response`.
- The host agent renders the final prose from the package. The **user** reviews
  and posts it. `mds-mcp-teams` never posts.

### Typical flow

```text
user asks "reply to the thread about X"
        |
        v
host agent -> mds-mcp-teams.whats_new / read_thread   (get the thread)
        |
        v
host agent -> <KB MCP>.search("X")                    (get docs/repos)
        |
        v
host agent -> mds-mcp-teams.draft_response(goal, thread, knowledge_context=[...])
        |
        v
host agent renders reply -> shows user -> user posts (if they choose)
```

## Why not have the server call another MCP

- It would couple `mds-mcp-teams` to a specific KB server and to MCP client
  plumbing it doesn't own.
- The host agent already holds the context and credentials for every MCP; it is
  the natural place to compose them.
- Keeping the server a pure, read-only tool surface preserves the read-only
  guarantee (ADR 0003) and makes it reusable with any host.

## Consequences

- `draft_response` is **context-in, package-out**; it does not invent facts and
  does not send. The quality of the draft depends on the host supplying good
  `knowledge_context`.
- A future convenience could add an optional `knowledge_mcp` hint, but any fetch
  stays host-side. Not in v1.
- Documented here so contributors don't try to make one MCP server call another.
