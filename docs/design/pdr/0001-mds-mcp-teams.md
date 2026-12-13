# PDR 0001: mds-mcp-teams — read-only Microsoft Teams MCP server

| Field      | Value |
| ---------- | ----- |
| Status     | Proposed |
| Owner      | DevNotes |
| Decided by | TBD |
| Date       | 2026-12-12 |
| Scope      | Product scope and decisions for the `mds-mcp-teams` repository |

## Context

The MDS family ships MCP integrations as separate `mds-mcp-*` repositories
(`mds-mcp-jira`, `mds-mcp-confluence`, `mds-mcp-slack`, `mds-mcp-teams`, …).
`mds-mcp-teams` gives an AI agent **read access to Microsoft Teams** so it can
find and triage what the user needs to act on, and draft replies — without ever
mutating Teams.

The driving requirements (verbatim from the stakeholder, adapted from the
Slack variant):

- Give **only read access** to Teams.
- It **can search** for things.
- It can **read new messages/threads**, **leave them unread**, **summarize**
  them, state **what is needed from the user** in whose name it reads, and give
  a **link to the message/thread**.
- It **prioritizes** messages/threads that must get a reply, or **joins the
  conversation** when user input should be available.
- It can **use another MCP** (e.g. a Knowledge Base) to **draft responses** —
  returned to the user, **not posted to Teams** — and those drafts can already
  contain links to docs, repos, and so on.

## Decision

Build `mds-mcp-teams` as a **read-only MCP server** in **Python** using the
official **`mcp` SDK** (`MCPServer`), talking to **Microsoft Graph** with
**delegated, read-only** permissions via the **device-code** flow.

### Scope (v1)

- **Read**: identity, teams, channels, chats, messages, threads, search.
- **Triage**: detect new / needs-the-user items, prioritize, explain, link.
- **Draft**: assemble a reply package (context + goal + knowledge links +
  outline) for the host agent to render; **never send**.
- **Never**: send, reply, react, edit, delete, mark-read, or any write.

### Out of scope (v1)

- Posting/sending messages or replies.
- Mail, calendar, calls, meetings, files, channels creation/management.
- Push notifications / subscriptions / webhooks (poll-on-demand only).
- An embedded LLM inside the server (summarization/prioritization are
  deterministic heuristics + host-agent reasoning).

## Success criteria

- Every tool is annotated `read_only=true` and no code path can mutate Teams.
- A user can sign in once (device code) and then search, read, triage, and get
  drafts through any MCP host over stdio.
- `whats_new` returns prioritized items each with a reason, a
  "what the user must do" line, and a deep link; Teams unread state is
  untouched.
- `draft_response` can weave in knowledge-base excerpts supplied by the host
  agent and returns a package that is clearly marked "not sent".

## Options considered

| Option | Verdict | Why |
| ------ | ------- | --- |
| Read-only, delegated, device-code | **Chosen** | Matches "read as the user", needs no admin-owned secret, least privilege. |
| Application (daemon) permissions | Rejected (v1) | Needs admin consent + a client secret; reads "as the app", not "as the user". Revisit for server deployments. |
| Embed an LLM to summarize | Rejected | Larger surface, cost, and it duplicates what the host agent already does. Keep the server deterministic. |
| Server calls another MCP for the KB | Rejected | MCP servers don't call each other; the host agent orchestrates. Expose `knowledge_context` instead. |

## Impact

- New repository and MCP server in the MDS family; hosts must register it.
- Requires a one-time Entra app registration per tenant (read-only scopes).

## Risks addressed

- **Accidental writes** — mitigated by read-only scopes + transport-level
  enforcement + no write tools (see ADR 0003).
- **Privacy / over-broad read** — mitigated by least-privileged scopes and
  on-demand, bounded fan-out in `whats_new`.

## Risks introduced

- **Token cache on disk** holds a delegated refresh token — protect the config
  dir; it is git-ignored.
- **Search/perf**: broad fan-out can be slow; mitigated by caps and by
  preferring `search_messages` for targeted queries.
- **Deep-link formats** can change; isolated in `links.py` and covered by tests.

## Open questions

- License: recommend Apache-2.0 to match the family — confirm.
- Do we need an explicit "mark reviewed" action (local-only) beyond `mark_seen`?
- Application-permission mode for unattended/server runs — future work?
