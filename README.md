# mds-mcp-teams

A **read-only** Model Context Protocol (MCP) server for **Microsoft Teams**. It
lets an AI agent search Teams, read new messages and threads, tell you what is
new and what needs *you*, and draft replies — without ever changing anything in
Teams.

Part of the **MDS** family (`mds-mcp-*` MCP servers) by DevNotes.

> **Read-only by design.** This server only ever reads. It cannot send messages,
> post replies, react, or mark anything read. Drafts are returned to you; you
> decide what to post. See the [read-only guarantees](#read-only-guarantees).

## What it can do

| Tool | Purpose |
|---|---|
| `whoami` | The signed-in user this server reads Teams as. |
| `list_teams` | Teams the user has joined. |
| `list_channels` | Channels in a team. |
| `list_chats` | Personal and group chats. |
| `read_channel_messages` | Recent messages in a channel (or the primary channel). |
| `read_channel_thread` | A channel message and its replies. |
| `read_chat_messages` | Recent messages in a chat. |
| `read_chat_thread` | A chat message and its replies. |
| `search_messages` | Keyword / KQL search across chat and channel messages. |
| `whats_new` | Prioritized list of what is new or needs the user, with links. |
| `draft_response` | Assemble a reply package (thread context + goal + knowledge links + outline). Never sends. |

Every tool is annotated `read_only=true` so MCP hosts can show and enforce it.

## How the requirements map

- **Read-only access** — only read-only Graph scopes are requested; the Graph
  client rejects every mutating call. See below.
- **Search** — `search_messages` uses the Microsoft Search API (`chatMessage`).
- **Read new messages/threads, leave them unread** — Graph reads never change
  your Teams unread state, and there is no mark-as-read capability. "New" is
  computed from a small local state file, not from Teams.
- **Summarize + what is needed from the user + link** — `whats_new` returns each
  item with a preview, `reasons`, `what_user_must_do`, and a deep `link` back to
  the message/thread.
- **Prioritize / join conversations** — `whats_new` scores items by @mentions,
  questions, action requests, and urgency, and flags `needs_reply`.
- **Use a Knowledge Base to draft responses** — MCP servers don't call each
  other; your **agent** orchestrates. Call a KB MCP (e.g. `mds-mcp-confluence`),
  then pass excerpts to `draft_response` via `knowledge_context`. It returns a
  package + outline for the agent to render; it never posts to Teams.

## Read-only guarantees

1. **Least-privileged scopes.** Only read scopes are requested (see
   `config.DEFAULT_SCOPES`). No `*.Write`, `*.Send`, or `*.Manage` scopes.
2. **Transport-level enforcement.** `GraphClient` allows `GET` everywhere plus
   `POST /search/query` (search is a read that uses POST). `PUT`/`PATCH`/`DELETE`
   raise `ReadOnlyViolation`.
3. **No write tools.** There is no send/reply/mark-read tool. `draft_response`
   returns text only.
4. **Unread state untouched.** Reading via Graph does not mark messages read;
   "new" tracking is a local JSON file under your config dir.

## Quickstart

Prereqs: Python 3.11+, [uv](https://docs.astral.sh/uv/), and a Microsoft Entra
app registration with read-only Graph permissions.

```bash
# 1) Install
cd mds-mcp-teams
uv sync                      # or: uv pip install -e ".[dev]"

# 2) Configure credentials
cp .env.example .env         # fill in client id + tenant id (see setup guide)

# 3) Sign in once (device code; caches a read-only token)
uv run mds-mcp-teams login

# 4) Sanity-check the tool list (no auth needed)
uv run mds-mcp-teams tools
```

Create the Entra app and grant the read-only permissions:
**[docs/setup-entra-app.md](docs/setup-entra-app.md)**.

### Register with an MCP host

The server speaks MCP over **stdio**. Example host config:

```json
{
  "mcpServers": {
    "mds-mcp-teams": {
      "command": "uv",
      "args": ["--directory", "/path/to/mds-mcp-teams", "run", "mds-mcp-teams"]
    }
  }
}
```

On first tool use the server will prompt a one-time device-code sign-in (it
prints a URL + code). Subsequent runs reuse the cached token.

## Configuration

Settings come from environment variables; a local `.env` is loaded if present.

| Variable | Required | Default | Meaning |
|---|---|---|---|
| `MDS_TEAMS_CLIENT_ID` | yes | — | Entra app (client) id. |
| `MDS_TEAMS_TENANT_ID` | yes | — | Tenant id. |
| `MDS_TEAMS_SCOPES` | no | read-only set | Space-separated OAuth scopes. |
| `MDS_TEAMS_AUTHORITY` | no | `https://login.microsoftonline.com` | Login authority. |
| `MDS_TEAMS_GRAPH_BASE_URL` | no | `https://graph.microsoft.com/v1.0` | Graph base URL. |
| `MDS_MCP_TEAMS_HOME` | no | `~/.config/mds-mcp-teams` | Token cache + state location. |

## Development

```bash
uv sync                      # install with dev extras
uv run pytest                # unit tests (no network / no creds needed)
uv run mds-mcp-teams tools   # list tools
uv run mcp dev src/mds_mcp_teams/server.py   # open MCP Inspector (optional)
```

## Project layout

```text
src/mds_mcp_teams/
  server.py        # builds the MCP server, mounts tools
  config.py        # env settings + read-only scope list
  auth.py          # MSAL device-code auth + token cache
  graph.py         # read-only Graph client (enforces read-only)
  models.py        # message normalization helpers
  links.py         # Teams deep-link builders
  state.py         # local "last seen" state (never writes to Teams)
  context.py       # dependency container
  tools/           # tool groups: teams, read, search, triage, draft
docs/
  design/          # PDR, ADRs, implementation plan
  setup-entra-app.md
tests/
```

## Design docs

- [Product Decision Record](docs/design/pdr/0001-mds-mcp-teams.md)
- [ADRs](docs/design/adr/) and [implementation plan](docs/design/implementation-plan.md)

## License

TBD — recommend **Apache-2.0** to match the MDS family. Confirm before publishing.
