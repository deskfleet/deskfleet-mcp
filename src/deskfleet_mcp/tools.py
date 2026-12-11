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
        "Read-only discovery step. Lists the bots available to this owner token, including availability, provider health and call eligibility. Call this before deskfleet_create_call to choose runtimeIds; it does not create or modify a Call.",
        {"type": "object", "properties": {}, "additionalProperties": False},
        readOnlyHint=True,
        openWorldHint=False,
    ),
    _tool(
        "deskfleet_resolve_pull_request",
        "Read-only GitHub lookup. Resolves a pull request URL to its repository and current head SHA. Use the returned headSha as expectedHeadSha when creating an exact-commit review Call; this tool does not modify the pull request.",
        {
            "type": "object",
            "properties": {
                "pullRequestUrl": {
                    "type": "string",
                    "format": "uri",
                    "description": "Full GitHub pull request URL, for example https://github.com/owner/repo/pull/123.",
                    "examples": ["https://github.com/deskbotdev/deskbot/pull/750"],
                }
            },
            "required": ["pullRequestUrl"],
            "additionalProperties": False,
        },
        readOnlyHint=True,
        openWorldHint=True,
    ),
    _tool(
        "deskfleet_create_call",
        "Start a new owner-away coding-bot Call and return its callId. For an exact-commit review, first call deskfleet_resolve_pull_request and provide both pullRequestUrl and expectedHeadSha; omit both for an unbound Call. Use deskfleet_send_turn for follow-ups, not this tool. Creating a Call is not idempotent.",
        {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 120,
                    "description": "Short human-readable title for the Call, 1-120 characters.",
                },
                "objective": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 4000,
                    "description": "What the selected bots should accomplish, including acceptance criteria and the evidence to return. 1-4000 characters.",
                },
                "runtimeIds": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^runtime_[a-f0-9]{32}$"},
                    "maxItems": 8,
                    "description": "Bots to include, using runtime IDs returned by deskfleet_list_bots. Up to 8; omit to let Deskfleet choose eligible bots.",
                },
                "coordinationMode": {
                    "type": "string",
                    "enum": ["broadcast", "coordinated"],
                    "description": "broadcast lets every selected bot answer independently; coordinated lets bots build on one another. Omit for the server default.",
                },
                "pullRequestUrl": {
                    "type": "string",
                    "format": "uri",
                    "description": "Full GitHub pull request URL. Provide together with expectedHeadSha for an exact-commit review; omit both for an unbound Call.",
                },
                "expectedHeadSha": {
                    "type": "string",
                    "pattern": "^[a-fA-F0-9]{40}$",
                    "description": "40-character Git commit SHA that the pull request head must still match. Provide with pullRequestUrl.",
                    "examples": ["9de60bb81a1f0c0e7d8a6f7e6c5b4a39281706f5"],
                },
                "continuesCallId": {
                    "type": "string",
                    "pattern": "^call_[a-f0-9]{32}$",
                    "description": "Existing Call ID to continue with its context. Omit to start an independent Call.",
                },
                "maxWallClockMinutes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10080,
                    "description": "Maximum wall-clock runtime in minutes, from 1 to 10080. Omit for the Deskfleet default.",
                },
                "maxInferencePasses": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum number of model inference passes, from 1 to 1000. Omit for the Deskfleet default.",
                },
                "maxToolRuns": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10000,
                    "description": "Maximum number of tool runs allowed, from 0 to 10000. Omit for the Deskfleet default.",
                },
                "maxRetries": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10,
                    "description": "Maximum retries per step, from 0 to 10. Omit for the Deskfleet default.",
                },
                "ownerAwayUntil": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Optional timestamp or duration string describing when the owner returns, used by the owner-away policy.",
                    "examples": ["2026-12-12T09:00:00+08:00"],
                },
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
        "Append a task or message to an existing Call and return the new turn. Use this after deskfleet_create_call for follow-ups or to ask bots to cross-check answers; use deskfleet_get_call to poll results. This tool does not create a Call. Sending the same content twice creates two turns, so avoid blind retries.",
        {
            "type": "object",
            "properties": {
                "callId": {
                    "type": "string",
                    "pattern": "^call_[a-f0-9]{32}$",
                    "description": "Call ID returned by deskfleet_create_call or found in a previous turn response.",
                },
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 12000,
                    "description": "Turn instruction or message, 1-12000 characters. State the specific question, follow-up, or cross-check request.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["task", "message"],
                    "default": "task",
                    "description": "task creates work for the bots; message adds conversational context. Defaults to task.",
                },
                "targetRuntimeIds": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^runtime_[a-f0-9]{32}$"},
                    "maxItems": 8,
                    "description": "Optional subset of runtime IDs already in this Call. Omit to send the turn to every participant; up to 8.",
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
        "Read-only status check for an existing Call. Returns state, participant answers and the structured verdict; poll until verdict is no longer pending. This tool does not send work or change the Call.",
        {
            "type": "object",
            "properties": {
                "callId": {
                    "type": "string",
                    "pattern": "^call_[a-f0-9]{32}$",
                    "description": "Call ID to inspect.",
                }
            },
            "required": ["callId"],
            "additionalProperties": False,
        },
        readOnlyHint=True,
        openWorldHint=False,
    ),
    _tool(
        "deskfleet_end_call",
        "Irreversibly end an active Call and cancel remaining work. Use only when stopping the Call; this cannot be undone and does not return answers. Use deskfleet_get_call first if the verdict is still needed.",
        {
            "type": "object",
            "properties": {
                "callId": {
                    "type": "string",
                    "pattern": "^call_[a-f0-9]{32}$",
                    "description": "Call ID to end.",
                }
            },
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
