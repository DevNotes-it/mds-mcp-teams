# 0002: Delegated, read-only Microsoft Graph auth (device code)

| Field      | Value |
| ---------- | ----- |
| Status     | Accepted |
| Date       | 2026-12-12 |
| Decided by | Dariusz Luber |
| Scope      | How `mds-mcp-teams` authenticates to Microsoft Graph |

## Context

The server must read Teams **in the name of the user** ("what is needed from the
user in whose name it reads it"), with **read-only** access. It runs as a local
subprocess spawned by an MCP host, so it cannot host a browser redirect.

## Decision

- Use **delegated** permissions (work or school account) via **MSAL**
  (`PublicClientApplication`).
- Use the **device-code flow** for sign-in; cache tokens on disk and refresh
  silently. First run prompts once.
- Request only **read-only scopes** (least privilege):

  ```text
  User.Read, User.ReadBasic.All, Team.ReadBasic.All, TeamMember.Read.All,
  Channel.ReadBasic.All, ChannelMessage.Read.All, Chat.Read, ChatMember.Read
  ```

- The app registration is a **public client** (no secret): enable *Allow public
  client flows* in Entra.

## Why delegated + device code

- **Delegated** scopes the reads to what the signed-in user can see and lets the
  server say "this is what *you* need to do".
- **Device code** fits a headless local subprocess: it prints a URL + code, the
  user approves in a browser, no redirect URI to manage.
- **Public client / no secret** avoids storing a client secret on disk.

## Options considered

| Option | Verdict | Why |
| ------ | ------- | --- |
| Delegated + device code | **Chosen** | Reads as the user; no secret; fits a local subprocess. |
| Application permissions (client credentials) | Rejected (v1) | Reads as the app, not the user; needs a secret + admin consent; better for a future server deployment. |
| Interactive browser redirect | Rejected | The subprocess cannot host the redirect cleanly. |
| On-Behalf-Of flow | Rejected | Needs a web API front-end; out of scope for a local tool. |

## Consequences

- Some read scopes (e.g. `ChannelMessage.Read.All`) may need **admin consent**
  in a tenant; the setup guide calls this out.
- The token cache is a refresh-token store — protect the config dir; it is
  git-ignored.
- A tenant could restrict scopes; the scope list is configurable via
  `MDS_TEAMS_SCOPES`.
