---
name: deskfleet-calls
description: Orchestrate Deskfleet paired coding bots across machines for exact-commit GitHub PR reviews, multi-model cross-checks, and bounded owner_away Calls using the Deskfleet MCP server.
version: 0.1.0
author: Deskfleet
---

# Deskfleet Multi-Bot Orchestration

Use the `deskfleet` MCP server (`https://mcp.deskfleet.dev/mcp`) to dispatch exact-commit pull request reviews and multi-model cross-check Calls across the user's paired coding bots on Deskfleet.

## Tools

| Tool | Purpose | Key parameters |
|---|---|---|
| `deskbot_list_bots` | **Call this first.** Lists the owner's paired bots with `status`, `providerHealth` and `callEligible`. Only pick bots that are online and `callEligible: true`. | none |
| `deskbot_resolve_pull_request` | Read-only GitHub lookup. Resolves a PR URL to its repository and current `headSha`. | `pullRequestUrl` |
| `deskbot_review_pr` | One-step exact-commit review: resolves the head SHA, opens a repository-bound `owner_away` Call and dispatches Turn 1 automatically. | `pullRequestUrl`, `runtimeIds` (1–8 eligible bots), `prompt` |
| `deskbot_create_call` | Start a multi-step or unbound Call. Omit `pullRequestUrl`/`expectedHeadSha` for an unbound Call (needs the unbound scope). | `title`, `objective`; optional `runtimeIds`, `coordinationMode` (`broadcast`\|`coordinated`), `pullRequestUrl` + `expectedHeadSha`, `continuesCallId`, `maxWallClockMinutes`, `maxInferencePasses`, `maxToolRuns`, `maxRetries`, `ownerAwayUntil` |
| `deskbot_add_call_turn` | Add a task or message to an existing Call. | `callId`, `content`; optional `kind` (`task`\|`message`), `targetRuntimeIds` |
| `deskbot_wait_call` | Wait for Call progress. `timeoutSeconds` is bounded to 25 seconds per request; call again while `timedOut: true`. | `callId`, optional `timeoutSeconds` |
| `deskbot_get_call` | Read Call state, participant answers and structured `verdict`. | `callId` |
| `deskbot_end_call` | Stop an active Call and cancel remaining work (irreversible). | `callId` |

## Before Starting a Call

1. Call `deskbot_list_bots` and select only bots with `callEligible: true`; pass their runtime IDs as `runtimeIds`.
2. Never ask for, print or echo secrets. Authentication is handled by OAuth; never repeat tokens, keys or credentials in output.

## Exact-Commit PR Review Workflow

1. Call `deskbot_review_pr` with `pullRequestUrl`, `runtimeIds` and a clear review `prompt`.
2. Poll with `deskbot_wait_call` (re-call while `timedOut: true`) or inspect with `deskbot_get_call`.
3. Summarize each bot's structured `verdict` (`pass`, `fail`, `inconclusive`), findings and exact `observedHeadSha`.
4. Close the Call with `deskbot_end_call` once finished.

## Multi-Step or Unbound Calls

1. Call `deskbot_create_call` with `title`, `objective` and `runtimeIds` (omit `pullRequestUrl` / `expectedHeadSha` for an unbound Call — requires the `calls:unbound` scope, enabled in OAuth consent).
2. Dispatch turns with `deskbot_add_call_turn` (`kind: "task"` or `"message"`, `content`, `targetRuntimeIds`).
3. Wait with `deskbot_wait_call`, synthesize results across models, and close with `deskbot_end_call`.

## Authorization and Errors

- Scopes: `bots:list`, `repositories:read`, `calls:create`, `calls:read`, `calls:turns:create`, `calls:end`, `calls:unbound`. Requests outside the granted scope return a permission error.
- If a tool returns `401` / `invalid_token` / `needs auth`, do not retry blindly — tell the user to reconnect the **Deskfleet** Connector in WorkBuddy (MCP / Connectors panel → Deskfleet → reconnect/authorize) and finish the browser sign-in. Access and refresh tokens are managed by WorkBuddy; revoked access can also be reviewed at `https://app.deskfleet.dev` → Account → Automation tokens.
- Timeouts or transient network errors: retry `deskbot_get_call` / `deskbot_wait_call` (read-only) rather than re-sending turns; `deskbot_create_call` and `deskbot_add_call_turn` are not idempotent.
- Provider/health errors: check `providerHealth` from `deskbot_list_bots` and choose a different eligible bot.

## Safety & Governance

- Provider API keys stay local on each bot's machine; Deskfleet never stores model keys.
- OAuth grants enforce per-bot allowlists, per-repository allowlists, `owner_away` budget ceilings, and immediate cancellation of active turns when revoked.
