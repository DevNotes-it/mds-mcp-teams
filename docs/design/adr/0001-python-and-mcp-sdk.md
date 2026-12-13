# 0001: Python and the `mcp` SDK for mds-mcp-teams

| Field      | Value |
| ---------- | ----- |
| Status     | Accepted |
| Date       | 2026-12-12 |
| Decided by | Dariusz Luber |
| Scope      | Language and MCP SDK for `mds-mcp-teams` |

## Context

`mds-mcp-teams` is an MCP server. It needs a language and an MCP SDK, and should
match the conventions of the MDS family.

Constraints:

- The MDS harness standardizes on **Python** for tooling (see
  `mds-harness/docs/design/adr/0001-python-for-tools.md`): readable, runs from a
  clone, agent-friendly.
- An official Python MCP SDK exists (`mcp` on PyPI) with a high-level
  `MCPServer` API that generates tool schemas from type hints and docstrings.
- The server is I/O-bound (Graph calls), so runtime speed is not decisive.

## Decision

Use **Python 3.11+** and the official **`mcp` SDK** (`MCPServer` from
`mcp.server`), served over **stdio** by default.

## Options considered

| Option | Verdict | Why |
| ------ | ------- | --- |
| Python + `mcp` SDK | **Chosen** | Matches the org language standard; typed tools from docstrings; official SDK; easy to review and for agents to modify. |
| TypeScript + `@modelcontextprotocol/sdk` | Rejected | Viable, but introduces a second language and npm toolchain against the org Python standard. |
| Go / Rust | Rejected | Compilation and distribution overhead not justified for an I/O-bound server. |

## Consequences

- Package layout `src/mds_mcp_teams/`, installed with `uv` / `pip`.
- Tools are plain typed functions with `ToolAnnotations(read_only_hint=True)`.
- Pin `mcp>=2,<3` (v2 renamed `FastMCP` to `MCPServer`); revisit on major bumps.
- Keep dependencies light: `mcp[cli]`, `msal`, `httpx`.
