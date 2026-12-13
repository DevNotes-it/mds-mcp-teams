# Implementation plan — mds-mcp-teams

Phased plan. Each phase is independently reviewable and testable. Status marks
what the scaffold already covers vs. what is next.

## Phase 0 — Scaffold (done in this pass)

- Repo layout, `pyproject.toml`, `.python-version`, `.gitignore`, `.env.example`.
- `config.py` (read-only scopes), `auth.py` (MSAL device code), `graph.py`
  (read-only client), `links.py`, `state.py`, `models.py`, `context.py`.
- Tool groups: `teams`, `read`, `search`, `triage`, `draft`.
- `server.py` (`MCPServer` + stdio), `__main__.py` (`serve` / `login` / `tools`).
- Tests: read-only enforcement, deep links, triage heuristics, state, and an
  in-memory server smoke test (all tools registered + read-only).
- Docs: README, PDR, ADRs, this plan, Entra setup guide.

**Exit:** `uv run pytest` green; `uv run mds-mcp-teams tools` lists all tools as
`read_only=True`. ✔ met.

## Phase 1 — Real-read hardening

- Exercise every read tool against a real tenant; fix payload-shape edge cases
  (mentions, rich cards, moderated channels, deleted messages).
- Handle Graph pagination (`@odata.nextLink`) beyond the first page.
- Respect `Retry-After` / throttle (429) with backoff.
- Strip/normalize rich-body HTML more faithfully (code blocks, links, @mentions).

**Exit:** read tools return faithful content on a real tenant; no crashes on
edge message shapes.

## Phase 2 — Triage quality

- Tune `whats_new` scoring with real usage; expose weights via config if needed.
- Thread-aware "needs reply": consider the **last** message in a thread, not just
  top-level, to decide whether the user still owes a response.
- De-dupe and group by conversation; cap fan-out with sensible defaults.
- Optional: `mark_seen` reviewed via a dedicated local command.

**Exit:** `whats_new` surfaces the right items in the right order on real data.

## Phase 3 — Drafting ergonomics

- Enrich `draft_response` with thread summarization seeds and cited links.
- Validate `knowledge_context` shape; surface citations cleanly.
- Document the host-agent orchestration recipe (ADR 0004) with a worked example.

**Exit:** a host can produce a grounded, link-rich draft the user can post.

## Phase 4 — Packaging & CI

- Decide license (recommend Apache-2.0). Add `LICENSE`.
- Add CI (lint + tests) and a release tag flow.
- Publish install/registration docs; add to the MDS harness roadmap list.

**Exit:** installable, registered, and maintained like the other `mds-mcp-*`.

## Open items

- Application-permission mode for unattended/server runs (future).
- Subscriptions/change-notifications for push "new message" (future; v1 polls).
