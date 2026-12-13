# Set up Microsoft Entra (one-time)

`mds-mcp-teams` reads Microsoft Graph as **you**, using a small Entra app
registration with **read-only** permissions. You do this once per tenant; the
app has **no secret** (it uses the device-code flow).

You need: a work/school account in the tenant, and rights to create an app
registration (or ask an admin).

## 1. Create the app registration

1. Open the **Entra admin center** → **Identity** → **Applications** → **App
   registrations** → **New registration**.
2. Name it (e.g. `mds-mcp-teams`).
3. **Supported account types**: *Accounts in this organizational directory only
   (single tenant)*.
4. **Redirect URI**: leave empty (device-code flow does not need one).
5. Create, then note two values from **Overview**:
   - **Application (client) ID** → `MDS_TEAMS_CLIENT_ID`
   - **Directory (tenant) ID** → `MDS_TEAMS_TENANT_ID`

## 2. Allow public client flows

1. In the app → **Authentication**.
2. Under **Advanced settings**, set **Allow public client flows** → **Yes**.
3. **Save**.

This lets the server sign in with the device-code flow (no client secret).

## 3. Add read-only Microsoft Graph permissions

1. In the app → **API permissions** → **Add a permission** → **Microsoft
   Graph** → **Delegated permissions**.
2. Add these **read-only** permissions (search for each by name):

   | Permission | Reads |
   | --- | --- |
   | `User.Read` | your profile |
   | `User.ReadBasic.All` | basic directory people |
   | `Team.ReadBasic.All` | teams you're in |
   | `TeamMember.Read.All` | team membership |
   | `Channel.ReadBasic.All` | channels |
   | `ChannelMessage.Read.All` | channel messages |
   | `Chat.Read` | your chats |
   | `ChatMember.Read` | chat membership |

3. Do **not** add any `*Write`, `*Send`, or `*Manage` permission. Read-only is
   the point.

## 4. Grant consent

- Some permissions (notably `ChannelMessage.Read.All`) show **requires admin
  consent**. Click **Grant admin consent for <tenant>** if you are an admin, or
  ask your admin to grant it.
- If you are not an admin and consent is blocked, ask your IT admin to complete
  step 3's consent. Until then, channel reads may return `403`.

> Search (`search_messages`) uses the Microsoft Search API over `chatMessage`
> and works with the read scopes above. If a tenant restricts search, the same
> read permissions apply.

## 5. Configure the server

```bash
cp .env.example .env
```

Fill in:

```dotenv
MDS_TEAMS_CLIENT_ID=<application (client) id>
MDS_TEAMS_TENANT_ID=<directory (tenant) id>
```

Then sign in once:

```bash
uv run mds-mcp-teams login
```

A browser opens a Microsoft login; approve the **device code** shown in the
terminal. The token is cached under `~/.config/mds-mcp-teams/` (git-ignored).

## Verify

```bash
uv run mds-mcp-teams tools        # lists the read-only tools
```

Then, from your MCP host, call `whoami` — it should return your profile.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `403 Forbidden` on channels | Admin consent missing | Grant consent (step 4). |
| Device flow won't start | Public client flows off | Enable in **Authentication** (step 2). |
| `MDS_TEAMS_CLIENT_ID is not set` | `.env` missing/placeholder | Copy `.env.example` and fill it in. |
| Channels/chats empty | Account not in any team/chat, or scopes not consented | Confirm scopes + that you have Teams access. |

## Security notes

- The cached token is a **refresh token** for your account — keep
  `~/.config/mds-mcp-teams/` private. It is excluded from git.
- The app can only **read**; it cannot send or change anything.
- To revoke access: remove the refresh token from
  `https://myapps.microsoft.com` (or ask admin to revoke the app), and delete
  the local token cache.
