# Handoff — continuing mds-mcp-teams on another instance

Last updated: 2026-12-13. Status: **Phase 0 (scaffold) complete and committed.**

This file is the continuation point. Read it first, then
[implementation-plan.md](implementation-plan.md) for the phase detail.

## Where things stand

- Repo: `git@github.com:DevNotes-it/mds-mcp-teams.git`, branch `main`.
- Read-only Microsoft Teams MCP server: **Python + `mcp` SDK v2** (`MCPServer`).
- **11 tools** registered, all annotated `read_only=true`: `whoami`,
  `list_teams`, `list_channels`, `list_chats`, `read_channel_messages`,
  `read_channel_thread`, `read_chat_messages`, `read_chat_thread`,
  `search_messages`, `whats_new`, `draft_response`.
- **18/18 tests pass** (offline: no network, no credentials needed).
- Verified by running: `uv run pytest`, `uv run mds-mcp-teams tools`,
  server builds over stdio.
- **NOT yet run against a real Teams tenant.** No Entra app registration exists
  yet — the user has not created one. First real task is the setup guide.

## How to verify quickly

```bash
cd mds-mcp-teams
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
uv run pytest                  # expect 18 passed
uv run mds-mcp-teams tools     # expect 11 tools, all read_only=True
```

## Environment facts (learned, don't re-derive)

- Built/tested with **Python 3.12** (uv-managed `.venv`). Host machine has 3.14;
  `requires-python = ">=3.11"`.
- **`mcp` SDK is pinned `>=2,<3` (installed 2.3.0).** v2 gotchas:
  - `FastMCP` no longer exists — use `from mcp.server import MCPServer`.
  - `ToolAnnotations` fields are snake_case in Python
    (`read_only_hint`, `open_world_hint`, …) but accept camelCase aliases.
  - Tool objects expose `input_schema` (not `inputSchema`).
  - Tests can use the in-memory client: `Client(build_server())` — no subprocess,
    no auth. `Client` auto-initializes on `__aenter__`; do not call `.initialize()`.
- `mcp` 2.3.0 depends on `httpx2`; our code uses plain **`httpx` 0.29** — they
  coexist fine (verified).
- Auth is lazy (device code on first use), so tool listing/`tools` CLI works
  without credentials.
- Conventions: **Conventional Commits** `type(scope): subject`
  (types: feat/fix/docs/refactor/test/build/ci/chore/perf) — family rule,
  changelog must be generatable from messages.

## Key design facts (decisions are final unless noted)

- **Read-only is enforced in depth** (ADR 0003): read-only scopes only;
  `GraphClient` allows `GET` + `POST /search/query` only — `PUT/PATCH/DELETE`
  raise `ReadOnlyViolation`; no write tools exist. Any new tool must keep this.
- **Scopes (delegated)**: `User.Read`, `User.ReadBasic.All`, `Team.ReadBasic.All`,
  `TeamMember.Read.All`, `Channel.ReadBasic.All`, `ChannelMessage.Read.All`,
  `Chat.Read`, `ChatMember.Read`.
- **Unread semantics**: Graph reads never change Teams unread state; there is no
  mark-as-read capability. "New" comes from a **local** `state.json`
  (`~/.config/mds-mcp-teams/`), never from Teams.
- **Deep links** (`links.py`, formats verified against Microsoft docs):
  - channel thread: `https://teams.microsoft.com/l/message/<channelId>/<messageId>?tenantId=&groupId=&parentMessageId=&createdTime=`
  - chat message: `https://teams.microsoft.com/l/message/<chatId>/<messageId>?context={"contextType":"chat"}`
  - ids contain `:` and `@` → must URL-encode; keep links < ~2048 chars.
- **Search**: `POST /search/query`, `entityTypes: ["chatMessage"]`, KQL
  `queryString` (supports `from:`, `sent>`, etc.).
- **Graph quirks**: channel/chat message lists don't support `$orderby` on
  `createdDateTime` → we sort client-side (newest first). Single-message GETs
  exist: `/teams/{t}/channels/{c}/messages/{id}` and
  `/chats/{id}/messages/{mid}` (used for thread roots).
- **KB drafting** (ADR 0004): MCP servers don't call MCP servers. The **host
  agent** orchestrates: KB MCP lookup → pass excerpts into `draft_response`
  (`knowledge_context=[{title,url,note}]`) → agent renders prose → user posts.
  `draft_response` never sends.
- **Prioritization** (`tools/triage.py`): deterministic scoring — @mention +3,
  urgent +3, action markers +2, question +1; `needs_reply` when someone else
  asks/mentions/questions. Host agent may re-rank/summarize from `reasons`.

## Pending decisions (ask before assuming)

- **License**: README says TBD; recommendation is **Apache-2.0** (matches MDS
  family). Confirm with Dariusz, then add `LICENSE`.
- Whether to commit a **`uv.lock`** for reproducibility (none generated yet;
  `uv pip install -e` was used, not `uv lock`).
- `mark_seen` semantics: currently opt-in local-only; decide if an explicit
  "mark reviewed" flow is wanted.
- Future (not v1): application-permission mode for unattended/server runs;
  push notifications/subscriptions.

## Next steps (in order)

1. **User creates the Entra app** per [../setup-entra-app.md](../setup-entra-app.md)
   (read-only delegated permissions; some need admin consent; enable *public
   client flows*). Then `cp .env.example .env`, fill ids, `uv run mds-mcp-teams login`.
2. **First real-tenant smoke**: `whoami` → `list_teams` → `list_channels` →
   `search_messages` → `whats_new` → `read_channel_thread`. Fix payload-shape
   edge cases found (mentions, rich cards, deleted messages).
3. **Phase 1 hardening** ([implementation-plan.md](implementation-plan.md)):
   pagination (`@odata.nextLink`), 429/backoff, richer HTML normalization.
4. **Phase 2 triage quality**: thread-aware `needs_reply` (look at the **last**
   message in a thread, not just top-level), de-dupe/group by conversation.
5. **Phase 3 drafting ergonomics**, **Phase 4 license + CI + packaging**.
6. **Optional follow-up**: mirror this design into **`mds-mcp-slack`** (repo
   cloned, still empty). Slack equivalents: read-only bot/user scopes
   (`channels:history`, `channels:read`, `search:read`, `users:read`),
   `conversations.history`/`conversations.replies`, `search.messages`,
   permalink `https://<workspace>.slack.com/archives/<channel>/p<ts>` (dots
   removed); same four-layer read-only enforcement, `whats_new` triage, and
   `draft_response` (never `chat.postMessage`).

## Pointers

| Doc | What |
| --- | --- |
| [../../README.md](../../README.md) | User-facing overview, tools, quickstart. |
| [pdr/0001-mds-mcp-teams.md](pdr/0001-mds-mcp-teams.md) | Scope, requirements, decisions, risks. |
| [adr/0001…0004](adr/) | Language, auth, read-only enforcement, KB orchestration. |
| [implementation-plan.md](implementation-plan.md) | Phases 0–4 with status. |
| [../setup-entra-app.md](../setup-entra-app.md) | Credential setup guide (for the user). |
