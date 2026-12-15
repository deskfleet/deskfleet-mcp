# Deskfleet Plugin for Antigravity

Orchestrate your paired AI bots across machines through [Deskfleet](https://deskfleet.dev)'s hosted OAuth 2.1 Streamable HTTP MCP server (`https://mcp.deskfleet.dev/mcp`). Run exact-commit GitHub pull request reviews or open unbound multi-model Calls to cross-check buying decisions, architecture trade-offs, vendor comparisons, research, and complex plans—using independent models whose API keys stay local on each machine.

## What This Plugin Provides

- **Hosted MCP Server (`deskfleet`)**: Connects to `https://mcp.deskfleet.dev/mcp` using MCP Streamable HTTP (`2025-11-25` / `2025-06-18`) and universal OAuth 2.1 discovery (RFC 9728 + RFC 8414 + PKCE `S256` + RFC 7591 DCR + MCP 2025-11-25 CIMD).
- **8 Orchestration Tools**:
  - `deskbot_list_bots` — list paired bots, online status, `providerHealth`, and `callEligible`
  - `deskbot_resolve_pull_request` — resolve a GitHub PR URL to its canonical repo and exact `headSha`
  - `deskbot_review_pr` — composite exact-commit PR review (resolve -> create Call -> dispatch Turn 1)
  - `deskbot_create_call` — open a PR-bound or unbound `owner_away` Call
  - `deskbot_add_call_turn` — dispatch a follow-up turn to selected bots
  - `deskbot_get_call` — read Call state, responses, and structured `verdict`
  - `deskbot_wait_call` — bounded long-poll for turn completion
  - `deskbot_end_call` — close a finished Call
- **Skill (`deskfleet-calls`)**: Guides multi-bot exact-commit PR reviews and unbound cross-check Calls.

## Authentication & Security

1. Sign in via OAuth 2.1 when prompted by Antigravity — your browser opens `https://app.deskfleet.dev/oauth/authorize` where you choose exact scopes, allowed bots, optional repository allowlists, and whether unbound Calls are permitted (off by default).
2. Provider API keys remain local on each bot's machine.
3. Disconnect at any time under **Account -> Automation tokens** on `https://app.deskfleet.dev` to immediately revoke access and cancel active turns.

## Documentation

- Automation & MCP Guide: https://deskfleet.dev/guides/automation
- Source Repository: https://github.com/deskfleet/deskfleet-mcp
