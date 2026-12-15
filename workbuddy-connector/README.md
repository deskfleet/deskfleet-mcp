# Deskfleet Connector for WorkBuddy

WorkBuddy Open Platform (`open.workbuddy.cn`) Connector package for listing Deskfleet MCP in the **Connector Marketplace (连接器市场)**.

## Files

- `connector-meta.json` — connector metadata, `auth_mode: "server-side"` with `mcp_oauth`
- `mcp.json` — hosted remote MCP (`streamableHttp`) at `https://mcp.deskfleet.dev/mcp`
- `icon.svg` — mask-friendly `d.` mark, pure vector paths (no `<text>`)
- `skills/deskfleet-calls/SKILL.md` — optional AI usage guide for the 8 hosted tools

## Before submitting

1. Complete developer onboarding and real-name verification at `open.workbuddy.cn`.
2. OAuth allow-listing (required for `server_auth`): WorkBuddy team must register the Connector, and Deskfleet's authorization server (`https://app.deskfleet.dev`) must accept WorkBuddy/CodeBuddy client names and their callback hosts (`*.workbuddy.cn`, `*.codebuddy.cn`, `*.workbuddy.ai`, `copilot.tencent.com`, `staging-codebuddy.tencent.com`). DCR, RFC 9728 metadata, `/.well-known/oauth-authorization-server`, and PKCE S256 are already live.
3. Self-check against the official Connector checklist, then submit the package to the WorkBuddy team for review. After approval, click publish to list in the Connector Marketplace.

## Notes

- One Connector = one MCP Server = one `auth_mode`.
- `server_auth` and `examples_zh` / `examples_en` require `minWorkbuddyVersion >= 4.24.0`.
- Do not hardcode credentials in any file.
