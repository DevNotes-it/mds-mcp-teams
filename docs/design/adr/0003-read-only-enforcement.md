# 0003: Read-only is enforced in depth, not just promised

| Field      | Value |
| ---------- | ----- |
| Status     | Accepted |
| Date       | 2026-12-12 |
| Decided by | Dariusz Luber |
| Scope      | How `mds-mcp-teams` guarantees it never mutates Teams |

## Context

"Read-only" is the core promise. A promise in a README is not enough; it must be
structurally impossible to write. At the same time, reading must keep working —
including search, which uses `POST /search/query` even though it is a read.

## Decision

Enforce read-only at **four layers**:

1. **Scopes.** Request only read-only Graph scopes (ADR 0002). No `*Write`,
   `*Send`, `*Manage` scope is ever requested.
2. **Transport.** `GraphClient.request` allows `GET` everywhere **plus**
   `POST /search/query` (the one read operation that uses POST). `PUT`, `PATCH`,
   and `DELETE` raise `ReadOnlyViolation`. The allow-list is explicit.
3. **Tool surface.** There is no send / reply / react / edit / delete /
   mark-read tool. `draft_response` returns text only and is annotated
   `read_only=true`, `destructive=false`.
4. **Annotations.** Every tool carries `ToolAnnotations(read_only_hint=True)` so
   MCP hosts can display — and policy-gate — the read-only nature.

### Why "unread" stays unread

Graph reads do **not** change the user's Teams read/unread state, and this
server has no mark-as-read capability. "New since last check" is derived from a
**local** JSON state file (`state.py`), never from Teams. So triaging cannot
accidentally mark messages read.

## Options considered

| Option | Verdict | Why |
| ------ | ------- | --- |
| Enforce at scopes + transport + tools + annotations | **Chosen** | Defense in depth; a mistake in one layer still can't write. |
| Trust scopes alone | Rejected | A future bug could add a write scope or a POST; transport guard catches it. |
| Ban POST entirely | Rejected | Would break `POST /search/query`, which is a read. Allow-list the one path. |

## Consequences

- `tests/test_readonly.py` asserts mutating methods raise and search/get pass.
- Adding any future tool must keep `read_only_hint=True` and must not add a
  mutating Graph method; the transport guard is the backstop.
- If a legitimate read ever needs another POST path, add it to
  `_ALLOWED_POST_PATHS` deliberately and document it.
