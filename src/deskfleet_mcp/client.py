"""Small, dependency-free client for the Deskfleet owner automation API."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

DEFAULT_BASE_URL = "https://app.deskfleet.dev"
DEFAULT_TIMEOUT_SEC = 30.0

OWNER_TOKEN_RE = re.compile(r"^dot_oat_[a-f0-9]{16}_[a-f0-9]{64}$")
CALL_ID_RE = re.compile(r"^call_[a-f0-9]{32}$")
RUNTIME_ID_RE = re.compile(r"^runtime_[a-f0-9]{32}$")
SHA_RE = re.compile(r"^[a-fA-F0-9]{40}$")

Transport = Callable[[str, str, Mapping[str, str], bytes | None, float], tuple[int, str]]


class DeskfleetError(Exception):
    """An API or configuration error that is safe to show to the caller."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class ConfigError(DeskfleetError):
    def __init__(self, message: str) -> None:
        super().__init__(0, "configuration_error", message)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


def _default_transport(
    method: str,
    url: str,
    headers: Mapping[str, str],
    body: bytes | None,
    timeout: float,
) -> tuple[int, str]:
    request = urllib.request.Request(url, data=body, headers=dict(headers), method=method)
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


def _origin(raw: str) -> str:
    value = raw.strip().rstrip("/")
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ConfigError("DESKFLEET_API_BASE must be an http(s) origin.")
    if parsed.username or parsed.password:
        raise ConfigError("DESKFLEET_API_BASE must not contain credentials.")
    if parsed.scheme != "https":
        raise ConfigError("DESKFLEET_API_BASE must use https://.")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ConfigError("DESKFLEET_API_BASE must be an origin, without a path, query, or fragment.")
    return f"https://{parsed.netloc}"


def base_url_from_env(env: Mapping[str, str]) -> str:
    raw = (env.get("DESKFLEET_API_BASE") or env.get("DESKBOT_BASE_URL") or DEFAULT_BASE_URL).strip()
    origin = _origin(raw)
    if origin != DEFAULT_BASE_URL and env.get("DESKFLEET_ALLOW_CUSTOM_BASE") != "1":
        raise ConfigError(
            "Custom DESKFLEET_API_BASE requires DESKFLEET_ALLOW_CUSTOM_BASE=1. "
            "This prevents sending an owner token to an unintended host."
        )
    return origin


def owner_token_from_env(env: Mapping[str, str]) -> str:
    token = (env.get("DESKFLEET_TOKEN") or env.get("DESKBOT_OWNER_TOKEN") or "").strip()
    if not token:
        raise ConfigError(
            "Set DESKFLEET_TOKEN (or DESKBOT_OWNER_TOKEN) to an owner automation token."
        )
    if not OWNER_TOKEN_RE.fullmatch(token):
        raise ConfigError("The owner token must match dot_oat_<16 hex>_<64 hex>.")
    return token


@dataclass(frozen=True)
class ClientConfig:
    base_url: str
    token: str

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "ClientConfig":
        return cls(base_url=base_url_from_env(env), token=owner_token_from_env(env))


def _require_text(value: Any, field: str, minimum: int, maximum: int) -> str:
    text = value.strip() if isinstance(value, str) else ""
    if not minimum <= len(text) <= maximum:
        raise DeskfleetError(
            400,
            f"invalid_{field}",
            f"{field} must be between {minimum} and {maximum} characters.",
        )
    return text


def _require_call_id(value: Any) -> str:
    if not isinstance(value, str) or not CALL_ID_RE.fullmatch(value):
        raise DeskfleetError(400, "invalid_call_id", "callId must match call_<32 hex characters>.")
    return value


def _runtime_ids(value: Any, field: str = "runtimeIds") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > 8:
        raise DeskfleetError(400, "invalid_runtime_ids", f"{field} must be a list of at most 8 runtime IDs.")
    result = []
    for item in value:
        text = str(item).strip()
        if not RUNTIME_ID_RE.fullmatch(text):
            raise DeskfleetError(400, "invalid_runtime_ids", "Each runtime ID must match runtime_<32 hex characters>.")
        result.append(text)
    return result


def _http_url(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise DeskfleetError(400, "invalid_url", f"{field} must be a string URL.")
    text = value.strip()
    parsed = urllib.parse.urlsplit(text)
    if not text or len(text) > 500 or parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise DeskfleetError(400, "invalid_url", f"{field} must be an http(s) URL up to 500 characters.")
    return text


class DeskfleetClient:
    def __init__(
        self,
        config: ClientConfig,
        *,
        transport: Transport | None = None,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    ) -> None:
        self.config = config
        self._transport = transport or _default_transport
        self._timeout_sec = timeout_sec

    def call_url(self, call_id: str) -> str:
        return f"{self.config.base_url}/?view=calls&type=call&id={urllib.parse.quote(call_id, safe='')}"

    def _request(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {
            "Authorization": f"Bearer {self.config.token}",
            "Accept": "application/json",
            "User-Agent": "deskfleet-mcp/0.1.0",
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"
        try:
            status, text = self._transport(method, f"{self.config.base_url}{path}", headers, payload, self._timeout_sec)
        except Exception as error:
            raise DeskfleetError(0, "network_error", f"Could not reach Deskfleet: {error}") from error

        try:
            parsed = json.loads(text) if text else {}
        except json.JSONDecodeError:
            parsed = {}
        if not 200 <= status < 300:
            error = parsed.get("error") if isinstance(parsed, dict) else None
            if isinstance(error, dict):
                code = str(error.get("code") or f"http_{status}")
                message = str(error.get("message") or "Deskfleet request failed.")
            else:
                code = f"http_{status}"
                message = str(parsed.get("message") or "Deskfleet request failed.") if isinstance(parsed, dict) else "Deskfleet request failed."
            raise DeskfleetError(status, code, message)
        if not isinstance(parsed, dict):
            raise DeskfleetError(502, "invalid_response", "Deskfleet returned a non-object response.")
        return parsed

    def list_bots(self) -> dict[str, Any]:
        return self._request("GET", "/api/automation/bots")

    def resolve_pull_request(self, pull_request_url: str) -> dict[str, Any]:
        url = _http_url(pull_request_url, "pullRequestUrl")
        return self._request("POST", "/api/automation/pull-requests/resolve", {"pullRequestUrl": url})

    def create_call(
        self,
        *,
        title: Any,
        objective: Any,
        runtime_ids: Sequence[str] | None = None,
        coordination_mode: str | None = None,
        repository_context: Mapping[str, Any] | None = None,
        continues_call_id: str | None = None,
        authorization: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "title": _require_text(title, "title", 1, 120),
            "objective": _require_text(objective, "objective", 1, 4000),
        }
        ids = _runtime_ids(runtime_ids)
        if ids:
            body["runtimeIds"] = ids
        if coordination_mode is not None:
            if coordination_mode not in {"broadcast", "coordinated"}:
                raise DeskfleetError(400, "invalid_coordination_mode", "coordinationMode must be broadcast or coordinated.")
            body["coordinationMode"] = coordination_mode
        if repository_context is not None:
            pr_url = _http_url(repository_context.get("pullRequestUrl"), "pullRequestUrl")
            sha = str(repository_context.get("expectedHeadSha") or "").strip()
            if not SHA_RE.fullmatch(sha):
                raise DeskfleetError(400, "invalid_expected_head_sha", "expectedHeadSha must be a 40-hex commit SHA.")
            body["repositoryContext"] = {"pullRequestUrl": pr_url, "expectedHeadSha": sha}
        if continues_call_id is not None:
            body["continuesCallId"] = _require_call_id(continues_call_id)
        if authorization is not None:
            body["authorization"] = dict(authorization)
        payload = self._request("POST", "/api/automation/calls", body)
        call = payload.get("call")
        call_id = call.get("session", {}).get("id") if isinstance(call, dict) else None
        if not isinstance(call_id, str) or not call_id:
            raise DeskfleetError(502, "invalid_call_response", "Deskfleet returned a Call without a session id.")
        return {"call": call, "callUrl": self.call_url(call_id)}

    def get_call(self, call_id: str) -> dict[str, Any]:
        safe_id = _require_call_id(call_id)
        payload = self._request("GET", f"/api/automation/calls/{urllib.parse.quote(safe_id, safe='')}")
        return {"call": payload.get("call"), "callUrl": self.call_url(safe_id)}

    def send_turn(
        self,
        call_id: str,
        *,
        content: Any,
        kind: str = "task",
        target_runtime_ids: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        safe_id = _require_call_id(call_id)
        if kind not in {"task", "message"}:
            raise DeskfleetError(400, "invalid_turn_kind", "kind must be task or message.")
        body: dict[str, Any] = {
            "kind": kind,
            "content": _require_text(content, "content", 1, 12000),
        }
        targets = _runtime_ids(target_runtime_ids, "targetRuntimeIds")
        if targets:
            body["targetRuntimeIds"] = targets
        payload = self._request("POST", f"/api/automation/calls/{urllib.parse.quote(safe_id, safe='')}/turns", body)
        return {"call": payload.get("call"), "callUrl": self.call_url(safe_id)}

    def end_call(self, call_id: str) -> dict[str, Any]:
        safe_id = _require_call_id(call_id)
        payload = self._request("POST", f"/api/automation/calls/{urllib.parse.quote(safe_id, safe='')}/end", {})
        return {"call": payload.get("call"), "callUrl": self.call_url(safe_id)}
