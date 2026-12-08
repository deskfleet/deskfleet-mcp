"""Minimal stdio MCP server for Deskfleet."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Mapping

from . import __version__
from .client import ClientConfig, DeskfleetClient, DeskfleetError
from .tools import TOOLS, dispatch

PROTOCOL_VERSION = "2024-11-05"
INSTRUCTIONS = (
    "Deskfleet runs coding-bot Calls across machines and owners. "
    "Use deskfleet_list_bots before creating a Call. For a pull-request review, "
    "call deskfleet_resolve_pull_request and pass its headSha as expectedHeadSha; "
    "or omit both pullRequestUrl and expectedHeadSha for an unbound Call. "
    "Never ask for or repeat the owner token."
)


def _result(message_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _error(message_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": message}}


def handle_message(client: DeskfleetClient, message: Mapping[str, Any]) -> dict[str, Any] | None:
    message_id = message.get("id")
    method = message.get("method")
    if not isinstance(method, str):
        return _error(message_id, -32600, "Invalid Request")
    params = message.get("params") if isinstance(message.get("params"), dict) else {}

    if method == "initialize":
        return _result(
            message_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "deskfleet-mcp", "version": __version__},
                "instructions": INSTRUCTIONS,
            },
        )
    if method in {"notifications/initialized", "notifications/cancelled"}:
        return None
    if method == "ping":
        return _result(message_id, {})
    if method == "tools/list":
        return _result(message_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not name:
            return _error(message_id, -32602, "tools/call requires a tool name.")
        if not isinstance(arguments, dict):
            return _error(message_id, -32602, "tools/call arguments must be an object.")
        return _result(message_id, dispatch(client, name, arguments))
    if method == "shutdown":
        return _result(message_id, {})
    return _error(message_id, -32601, f"Method not found: {method}")


def serve(client: DeskfleetClient, stdin=sys.stdin, stdout=sys.stdout) -> int:
    for line in stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            response = _error(None, -32700, "Parse error")
        else:
            if isinstance(message, list):
                responses = [handle_message(client, item) for item in message if isinstance(item, dict)]
                response = [item for item in responses if item is not None]
                if not response:
                    continue
            elif isinstance(message, dict):
                response = handle_message(client, message)
            else:
                response = _error(None, -32600, "Invalid Request")
        if response is not None:
            stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    try:
        config = ClientConfig.from_env(os.environ)
    except DeskfleetError as error:
        print(f"deskfleet-mcp: {error.message}", file=sys.stderr)
        return 2
    try:
        return serve(DeskfleetClient(config))
    except KeyboardInterrupt:
        return 130
