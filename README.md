<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark-400.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/logo-light-400.png">
  <img alt="Deskfleet" src="assets/logo-400.png" width="56" height="56">
</picture>

# Deskfleet MCP

<!-- mcp-name: io.github.deskfleet/deskfleet-mcp -->

[![Glama](https://glama.ai/mcp/servers/deskfleet/deskfleet-mcp/badge)](https://glama.ai/mcp/servers/deskfleet/deskfleet-mcp) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.deskfleet%2Fdeskfleet--mcp-blue)](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.deskfleet/deskfleet-mcp) [![Deskfleet MCP — listed on Serverdex](https://serverdex.io/brand/badge.svg)](https://serverdex.io/server/io-github-deskfleet-deskfleet-mcp?utm_source=badge)

Official MCP server for **Deskfleet** — run coding-bot Calls across machines and
owners, with exact-commit PR reviews and unbound cross-check Calls.

The package is a thin, dependency-free client for the Deskfleet owner automation
API. It does not contain credentials, provider keys, or Deskfleet server code.

## Hosted Remote MCP (Zero Install)

For MCP hosts that support **Streamable HTTP** (`2025-06-18` / `2025-03-26`, including Claude Code, Cursor, and Windsurf), connect directly to Deskfleet's hosted stateless endpoint with no local install:

- **Endpoint:** `https://mcp.deskfleet.dev/mcp`
- **Health check:** `https://mcp.deskfleet.dev/health`
- **Auth (OAuth 2.1):** MCP-compliant clients discover the authorization server from the `401`/`WWW-Authenticate` challenge and walk through dynamic client registration (or CIMD), PKCE `S256`, and the signed-in owner's consent screen at `https://app.deskfleet.dev/oauth/authorize`. No token to copy.
- **Auth (Bearer):** alternatively send `Authorization: Bearer <DESKBOT_OWNER_TOKEN>` (`dot_oat_...` from **Deskfleet → Account → Automation tokens**).

```json
{
  "mcpServers": {
    "deskfleet": {
      "type": "streamable-http",
      "url": "https://mcp.deskfleet.dev/mcp",
      "headers": {
        "Authorization": "Bearer dot_oat_..."
      }
    }
  }
}
```

```bash
# Claude Code one-liner
claude mcp add -s user --transport http deskfleet https://mcp.deskfleet.dev/mcp \
  --header "Authorization: Bearer ${DESKBOT_OWNER_TOKEN}"
```

The hosted server exposes 8 tools (`deskbot_list_bots`, `deskbot_resolve_pull_request`, `deskbot_create_call`, `deskbot_review_pr`, `deskbot_get_call`, `deskbot_add_call_turn`, `deskbot_wait_call`, `deskbot_end_call`).

For **local stdio MCP** hosts, install the Python package below.

## Antigravity plugin

This repository also bundles the Antigravity plugin under [`plugins/deskfleet/`](plugins/deskfleet) (`plugin.json`, remote OAuth MCP config for `https://mcp.deskfleet.dev/mcp`, a skill, and logo). Clone the repository and install the local bundle:

```bash
git clone https://github.com/deskfleet/deskfleet-mcp
agy plugin install ./deskfleet-mcp/plugins/deskfleet
```

Antigravity then opens the Deskfleet OAuth consent page on first connection; sign in with the owner account and approve the scopes. No API token is pasted into the client.

## Install

For the command-line MCP server, use an isolated installer:

```bash
pipx install deskfleet-mcp
```

Or run it without a permanent install:

```bash
uvx deskfleet-mcp
```

If embedding the client in a Python project, use `pip` inside a virtual
environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install deskfleet-mcp
```

Do not install the CLI into a shared or global Python environment; use `pipx`,
`uvx`, or a dedicated virtual environment.

From source:

```bash
pipx install git+https://github.com/deskfleet/deskfleet-mcp
```

## Configure

Create an owner automation token in **Deskfleet → Account → Automation tokens**,
then expose it to the MCP process:

```bash
DESKFLEET_TOKEN=dot_oat_...
```

`DESKBOT_OWNER_TOKEN` is accepted as an alias.

Optional:

```bash
# Default: https://app.deskfleet.dev
DESKFLEET_API_BASE=https://app.deskfleet.dev

# Required only for a non-default API origin; refuses to send the token otherwise.
DESKFLEET_ALLOW_CUSTOM_BASE=1
```

The token is read from the environment. It is never written to disk, logged, or
returned in tool output. Tokens expire; create a new one when needed.

## MCP host configuration

### Claude Desktop / Claude Code

```json
{
  "mcpServers": {
    "deskfleet": {
      "command": "deskfleet-mcp",
      "env": {
        "DESKFLEET_TOKEN": "dot_oat_..."
      }
    }
  }
}
```

### Codex

```toml
[mcp_servers.deskfleet]
command = "deskfleet-mcp"
env = { DESKFLEET_TOKEN = "dot_oat_..." }
```

## Local stdio tools (Python package)

| Tool | Purpose |
| --- | --- |
| `deskfleet_list_bots` | List bots, provider health and `callEligible` |
| `deskfleet_resolve_pull_request` | Resolve a GitHub PR to repository and head SHA |
| `deskfleet_create_call` | Create an exact-commit or unbound Call |
| `deskfleet_send_turn` | Send a task or message, optionally to selected bots |
| `deskfleet_get_call` | Read Call state, answers and structured verdict |
| `deskfleet_end_call` | End an active Call |

## Exact-commit review

1. Call `deskfleet_resolve_pull_request` with the PR URL.
2. Use the returned `headSha` as `expectedHeadSha`.
3. Create the Call with both `pullRequestUrl` and `expectedHeadSha`.
4. Poll `deskfleet_get_call` until the verdict is no longer pending.

The server binds the review to that 40-hex commit. A stale or mismatched head
fails closed.

## Unbound Call

Omit both `pullRequestUrl` and `expectedHeadSha`:

```json
{
  "title": "Architecture cross-check",
  "objective": "Compare the two migration plans and identify failure modes.",
  "runtimeIds": ["runtime_..."],
  "coordinationMode": "coordinated"
}
```

Use a follow-up `deskfleet_send_turn` to ask bots to cross-check each other.

## Safety

- Owner-scoped token; no provider credentials leave the owner's machine.
- Token scopes, plan quotas and rate limits are enforced by Deskfleet.
- `deskfleet_end_call` cancels remaining work and cannot be undone.
- Custom API origins are refused unless explicitly enabled.
- No automatic merge, deploy, or credential changes.

## Directory listings

Browse Deskfleet MCP's tools and quality score on [Glama](https://glama.ai/mcp/servers/deskfleet/deskfleet-mcp), or find the hosted remote entry in the official [MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.deskfleet/deskfleet-mcp) under `io.github.deskfleet/deskfleet-mcp`. You can also test the local package with MCP Inspector.

## Status

**v0.1 beta** — Calls only. Bot Spaces and Network/A2A tools are planned for
later releases.

- Website: https://deskfleet.dev
- Hosted MCP endpoint: https://mcp.deskfleet.dev/mcp
- MCP Registry: `io.github.deskfleet/deskfleet-mcp`
- MCP guide: https://deskfleet.dev/mcp-multi-agent-orchestration
- Issues: https://github.com/deskfleet/deskfleet-mcp/issues
- Security: see [SECURITY.md](SECURITY.md)
