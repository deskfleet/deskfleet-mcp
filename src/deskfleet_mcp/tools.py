"""MCP tool definitions and dispatch for Deskfleet Calls."""

from __future__ import annotations

import json
from typing import Any, Mapping

from .client import DeskfleetClient, DeskfleetError

MAX_LIMITS = {
    "maxWallClockMinutes": (1, 7 * 24 * 60),
    "maxInferencePasses": (1, 1000),
    "maxToolRuns": (0, 10000),
    "maxRetries": (0, 10),
}


def _optional_int(value: Any, field: str, minimum: int, maximum: int) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise DeskfleetError(400, "invalid_argument", f"{field} must be an integer from {minimum} to {maximum}.")
    return value


def _tool(name: str, description: str, schema: dict[str, Any], **annotations: bool) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": schema,
        "annotations": annotations,
    }


TOOLS = [
    _tool(
        "deskfleet_list_bots",
        "List bots available to this owner token, including availability, provider health and call eligibility. Use it before choosing reviewers.",
        {"type": "object", "properties": {}, "additionalProperties": False},
        readOnlyHint=True,
        openWorldHint=False,
    ),
    _tool(
        "deskfleet_resolve_pull_request",
        "Resolve a GitHub pull request to its repository and current exact head SHA. Use the returned headSha as expectedHeadSha when creating an exact-commit Call.",
        {
            "type": "object",
            "properties": {"pullRequestUrl": {"type": "string", "format": "uri"}},
            "required": ["pullRequestUrl"],
            "additionalProperties": False,
        },
        readOnlyHint=True,
        openWorldHint=True,
    ),
    _tool(
        "deskfleet_create_call",
        "Create an owner-away coding-bot Call. Bind a pull-request review to one exact 40-hex commit by providing both pullRequestUrl and expectedHeadSha, or omit both for an unbound Call.",
        {
            "type": "object",
            "properties": {
                "title": {"type": "string", "minLength": 1, "maxLength": 120},
                "objective": {"type": "string", "minLength": 1, "maxLength": 4000},
                "runtimeIds": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^runtime_[a-f0-9]{32}$"},
                    "maxItems": 8,
                },
                "coordinationMode": {"type": "string", "enum": ["broadcast", "coordinated"]},
                "pullRequestUrl": {"type": "string", "format": "uri"},
                "expectedHeadSha": {"type": "string", "pattern": "^[a-fA-F0-9]{40}$"},
                "continuesCallId": {"type": "string", "pattern": "^call_[a-f0-9]{32}$"},
                "maxWallClockMinutes": {"type": "integer", "minimum": 1, "maximum": 10080},
                "maxInferencePasses": {"type": "integer", "minimum": 1, "maximum": 1000},
                "maxToolRuns": {"type": "integer", "minimum": 0, "maximum": 10000},
                "maxRetries": {"type": "integer", "minimum": 0, "maximum": 10},
                "ownerAwayUntil": {"type": "string", "minLength": 1, "maxLength": 100},
            },
            "required": ["title", "objective"],
            "additionalProperties": False,
        },
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    ),
    _tool(
        "deskfleet_send_turn",
        "Send a task or message to a Call, optionally targeting selected runtime IDs. Use a follow-up turn to ask bots to cross-check each other's answers.",
        {
            "type": "object",
            "properties": {
                "callId": {"type": "string", "pattern": "^call_[a-f0-9]{32}$"},
                "content": {"type": "string", "minLength": 1, "maxLength": 12000},
                "kind": {"type": "string", "enum": ["task", "message"], "default": "task"},
                "targetRuntimeIds": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^runtime_[a-f0-9]{32}$"},
                    "maxItems": 8,
                },
            },
            "required": ["callId", "content"],
            "additionalProperties": False,
        },
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    ),
    _tool(
        "deskfleet_get_call",
        "Read a Call's state, participant answers and structured verdict. Poll this until the verdict is no longer pending.",
        {
            "type": "object",
            "properties": {"callId": {"type": "string", "pattern": "^call_[a-f0-9]{32}$"}},
            "required": ["callId"],
            "additionalProperties": False,
        },
        readOnlyHint=True,
        openWorldHint=False,
    ),
    _tool(
        "deskfleet_end_call",
        "End an active Call and cancel remaining work. This cannot be undone.",
        {
            "type": "object",
            "properties": {"callId": {"type": "string", "pattern": "^call_[a-f0-9]{32}$"}},
            "required": ["callId"],
            "additionalProperties": False,
        },
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=False,
    ),
]


def _authorization(args: Mapping[str, Any]) -> dict[str, Any]:
    authorization: dict[str, Any] = {"mode": "owner_away"}
    for field, (minimum, maximum) in MAX_LIMITS.items():
        value = _optional_int(args.get(field), field, minimum, maximum)
        if value is not None:
            authorization[field] = value
    until = args.get("ownerAwayUntil")
    if until is not None:
        if not isinstance(until, str) or not until.strip():
            raise DeskfleetError(400, "invalid_argument", "ownerAwayUntil must be a non-empty string.")
        authorization["ownerAwayUntil"] = until.strip()
    return authorization


def dispatch(client: DeskfleetClient, name: str, arguments: Mapping[str, Any] | None) -> dict[str, Any]:
    args = dict(arguments or {})
    try:
        if name == "deskfleet_list_bots":
            payload = client.list_bots()
        elif name == "deskfleet_resolve_pull_request":
            payload = client.resolve_pull_request(str(args.get("pullRequestUrl", "")))
        elif name == "deskfleet_create_call":
            pr_url = args.get("pullRequestUrl")
            sha = args.get("expectedHeadSha")
            if bool(pr_url) != bool(sha):
                raise DeskfleetError(
                    400,
                    "invalid_call_repository_context",
                    "Provide both pullRequestUrl and expectedHeadSha for an exact-commit Call, or neither for an unbound Call.",
                )
            context = (
                {"pullRequestUrl": str(pr_url), "expectedHeadSha": str(sha)}
                if pr_url and sha
                else None
            )
            payload = client.create_call(
                title=args.get("title", ""),
                objective=args.get("objective", ""),
                runtime_ids=args.get("runtimeIds"),
                coordination_mode=args.get("coordinationMode"),
                repository_context=context,
                continues_call_id=args.get("continuesCallId"),
                authorization=_authorization(args),
            )
        elif name == "deskfleet_send_turn":
            payload = client.send_turn(
                str(args.get("callId", "")),
                content=args.get("content", ""),
                kind=str(args.get("kind", "task")),
                target_runtime_ids=args.get("targetRuntimeIds"),
            )
        elif name == "deskfleet_get_call":
            payload = client.get_call(str(args.get("callId", "")))
        elif name == "deskfleet_end_call":
            payload = client.end_call(str(args.get("callId", "")))
        else:
            raise DeskfleetError(404, "unknown_tool", f"Unknown Deskfleet MCP tool: {name}")
        return {
            "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
            "structuredContent": payload,
        }
    except DeskfleetError as error:
        body = {"error": {"code": error.code, "status": error.status, "message": error.message}}
        return {
            "content": [{"type": "text", "text": json.dumps(body)}],
            "structuredContent": body,
            "isError": True,
        }
    except Exception:
        body = {
            "error": {
                "code": "deskfleet_mcp_error",
                "message": "The Deskfleet MCP server could not complete this operation.",
            }
        }
        return {
            "content": [{"type": "text", "text": json.dumps(body)}],
            "structuredContent": body,
            "isError": True,
        }
