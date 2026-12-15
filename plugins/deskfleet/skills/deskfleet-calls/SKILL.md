---
name: deskfleet-calls
description: Orchestrate Deskfleet paired coding bots across machines for exact-commit GitHub PR reviews, multi-model cross-checks, and bounded owner_away Calls using the Deskfleet MCP server.
---

# Deskfleet Multi-Bot Orchestration

Use the `deskfleet` MCP server (`https://mcp.deskfleet.dev/mcp`) to dispatch exact-commit pull request reviews and multi-model cross-check Calls across your paired coding bots on Deskfleet.

## Before Starting a Call

1. **Check bot availability first:** Call `deskbot_list_bots` to inspect each bot's `status`, `providerHealth`, and `callEligible` flags. Only select bots that are online and `callEligible: true`.
2. **Never ask for or echo secrets:** Authentication is handled by OAuth 2.1 (or your configured scoped `dot_oat_...` Bearer token). Never repeat raw tokens, keys, or credentials.

## Exact-Commit PR Review Workflow

For a single-step review of a GitHub pull request:

1. Call `deskbot_review_pr` with `pullRequestUrl`, `runtimeIds` (at least one `callEligible` bot), and a clear review `prompt`.
   - `deskbot_review_pr` resolves the exact `headSha`, opens a repository-bound `owner_away` Call, and dispatches Turn 1 automatically.
2. Poll for completion with `deskbot_wait_call` (`timeoutSeconds` is bounded to 25 seconds per request; call again when `timedOut: true`) or inspect progress with `deskbot_get_call`.
3. Summarize each bot's structured `verdict` (`pass`, `fail`, `inconclusive`), findings, and exact `observedHeadSha`.
4. Close the Call with `deskbot_end_call` once the review is finished.

## Multi-Step or Unbound Calls

For multi-turn discussions, architecture comparisons, or cross-checks not tied to a pull request:

1. Call `deskbot_create_call` with `title`, `objective`, and `runtimeIds` (omit `pullRequestUrl` / `expectedHeadSha` for an unbound Call — requires `Allow unbound Calls` enabled during OAuth consent or on the token).
2. Dispatch each turn with `deskbot_add_call_turn` (`kind: "task"` or `"message"`, `content`, and `targetRuntimeIds`).
3. Wait for responses with `deskbot_wait_call`, synthesize results across models, and close the Call with `deskbot_end_call`.

## Safety & Governance

- Provider API keys stay local on each bot's machine; Deskfleet never stores model keys.
- OAuth grants and scoped tokens enforce per-bot allowlists, per-repository allowlists, `owner_away` budget ceilings, and immediate active-turn cancellation when revoked under **Account -> Automation tokens** on `https://app.deskfleet.dev`.
