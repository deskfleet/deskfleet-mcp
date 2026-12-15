# Deskfleet MCP — install guide for Cline

Deskfleet MCP connects Cline to Deskfleet: list paired coding bots and run
governed multi-bot Calls — exact-commit GitHub PR reviews or unbound
cross-model cross-checks.

There are two ways to install. Prefer **Option A (hosted remote server)** —
it needs no local install and signs in with OAuth. Use Option B only when the
user wants a local stdio process or cannot use remote OAuth.

## Option A — Hosted remote server (recommended, zero install)

- **Endpoint:** `https://mcp.deskfleet.dev/mcp`
- **Transport:** Streamable HTTP — in Cline JSON, `"type": "streamableHttp"`
  (camelCase; omitting `type` makes Cline fall back to legacy SSE)
- **Auth:** OAuth 2.1. No token to paste. Cline discovers the authorization
  server from the `401` challenge, registers itself, and opens
  `https://app.deskfleet.dev/oauth/authorize` for the owner to sign in and
  approve. Scopes and quotas are enforced by Deskfleet.

### In the Cline IDE extension

1. Open the MCP Servers panel → **Remote Servers** tab.
2. Server Name: `deskfleet` · Server URL:
   `https://mcp.deskfleet.dev/mcp` · Transport Type: **Streamable HTTP**.
3. Click **Add Server**, then **Authenticate** and finish the Deskfleet owner
   sign-in in the browser.

### In Cline CLI

```bash
cline mcp add deskfleet https://mcp.deskfleet.dev/mcp --transport http --yes
```

Then run `cline mcp` → **Authorize OAuth** for `deskfleet` (or reconnect when
prompted) and finish sign-in in the browser.

### Or edit `cline_mcp_settings.json` directly

- CLI: `~/.cline/data/settings/cline_mcp_settings.json` (override with
  `CLINE_MCP_SETTINGS_PATH`)
- IDE: MCP Servers → Configure → Configure MCP Servers

```json
{
  "mcpServers": {
    "deskfleet": {
      "type": "streamableHttp",
      "url": "https://mcp.deskfleet.dev/mcp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

Save, then authorize OAuth (reconnect/restart the server) and finish sign-in
in the browser. Do not put a token in this file for Option A.

**Bearer alternative:** if the user already has an owner automation token
(`dot_oat_...` from **Deskfleet → Account → Automation tokens**), add
`"headers": { "Authorization": "Bearer dot_oat_..." }` and skip OAuth. Treat
the token as a secret — never commit it or log it.

## Option B — Local stdio server (Python ≥ 3.11)

Use when the user wants a local process. Requires `pipx`/`uvx` (or a dedicated
Python virtual environment). Do not install into a shared/global `pip`.

```bash
pipx install deskfleet-mcp
# or run without a permanent install:
uvx deskfleet-mcp
```

Create an owner automation token in **Deskfleet → Account → Automation
tokens**, then add this to `cline_mcp_settings.json` (same paths as above):

```json
{
  "mcpServers": {
    "deskfleet": {
      "command": "uvx",
      "args": ["deskfleet-mcp"],
      "env": {
        "DESKFLEET_TOKEN": "dot_oat_..."
      },
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

`DESKBOT_OWNER_TOKEN` is accepted as an alias for `DESKFLEET_TOKEN`. The token
is read from the environment and is never written to disk, logged, or returned
in tool output.

## Verify

- **Hosted (Option A)** exposes 8 tools: `deskbot_list_bots`,
  `deskbot_resolve_pull_request`, `deskbot_create_call`, `deskbot_review_pr`,
  `deskbot_get_call`, `deskbot_add_call_turn`, `deskbot_wait_call`,
  `deskbot_end_call`. Call `deskbot_list_bots` and expect a JSON list of the
  owner's paired bots with status, provider health, and `callEligible`.
- **Local stdio (Option B)** exposes 6 tools: `deskfleet_list_bots`,
  `deskfleet_resolve_pull_request`, `deskfleet_create_call`,
  `deskfleet_send_turn`, `deskfleet_get_call`, `deskfleet_end_call`. Call
  `deskfleet_list_bots`.
- The first tool call may prompt for approval (`autoApprove` is empty).
- If OAuth fails: use a current Cline version, select Streamable HTTP, retry
  **Authenticate**, and make sure the browser redirect completes.

## Links

- Repo: https://github.com/deskfleet/deskfleet-mcp
- Guide: https://deskfleet.dev/mcp-multi-agent-orchestration
- Support: support@deskfleet.dev
