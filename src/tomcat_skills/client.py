"""Dependency-free client for the Editor's loopback API; also usable by Skills."""
from __future__ import annotations

import argparse
from collections import OrderedDict
import json
import os
from pathlib import Path
import threading
import urllib.error
import urllib.request
import uuid

from .tools import BY_NAME, READ_ONLY
from .config import resolve_connection


class AutomationError(Exception):
    def __init__(self, code, message, request_id=None):
        super().__init__(message)
        self.code, self.request_id = code, request_id

    def result(self):
        error = {"code": self.code, "message": str(self)}
        if self.request_id:
            error["request_id"] = self.request_id
        return {"ok": False, "error": error}


class Client:
    def __init__(self, project=None, port=None, token=None, timeout=70, config=None):
        self.project, self.port, self.token = resolve_connection(project, port, token, config)
        self.url = f"http://127.0.0.1:{self.port}"
        self.timeout = timeout
        self.session = None
        self.requests = OrderedDict()
        self.lock = threading.RLock()
        # Never send bearer tokens via an environment-configured HTTP proxy.
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _send(self, path, payload=None):
        try:
            data = None if payload is None else json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise AutomationError("INVALID_ARGUMENT", "Arguments must be finite, JSON-compatible values.") from exc
        request = urllib.request.Request(self.url + path, data=data, headers={
            "Authorization": "Bearer " + self.token, "Content-Type": "application/json"})
        try:
            with self.http.open(request, timeout=self.timeout) as response:
                body = response.read(16 * 1024 * 1024 + 1)
                if len(body) > 16 * 1024 * 1024:
                    raise AutomationError("RESPONSE_TOO_LARGE", "Use pagination or narrower queries.")
                result = json.loads(body)
                if not isinstance(result, dict) or type(result.get("ok")) is not bool:
                    raise AutomationError("OUTCOME_UNKNOWN", "Editor returned an invalid response envelope; inspect state before retrying writes.")
                return result
        except urllib.error.HTTPError as exc:
            code = "OUTCOME_UNKNOWN" if exc.code >= 500 else "HTTP_REJECTED"
            raise AutomationError(code, f"Editor HTTP {exc.code}; check connection settings and editor state.") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise AutomationError("OUTCOME_UNKNOWN", "Connection failed or response was incomplete. Do not repeat a write with a new request ID.") from exc

    def status(self, allow_project_change=False):
        result = self._send("/health")
        if not result.get("ok"):
            raise AutomationError("HEALTH_FAILED", str(result.get("error")))
        data = result["data"]
        if not allow_project_change and os.path.normcase(os.path.realpath(data["project"])) != os.path.normcase(os.path.realpath(self.project)):
            raise AutomationError("PROJECT_MISMATCH", "The connected Editor has a different project open.")
        if data["protocol_version"] != 1:
            raise AutomationError("VERSION_MISMATCH", "Unsupported automation protocol.")
        if self.session is not None and self.session != data["session_id"]:
            raise AutomationError("SESSION_MISMATCH", "Editor restarted. Reconnect the client; old requests must not be replayed.")
        self.session = data["session_id"]
        return result

    def call(self, name, arguments=None):
        with self.lock:
            try:
                if name not in BY_NAME:
                    raise AutomationError("UNKNOWN_TOOL", name)
                if arguments is not None and not isinstance(arguments, dict):
                    raise AutomationError("INVALID_ARGUMENT", "Tool arguments must be an object.")
                arguments = dict(arguments or {})
                # Validate key shape here; native code remains authoritative for values.
                schema = BY_NAME[name]["inputSchema"]
                if set(arguments) - set(schema["properties"]) or set(schema["required"]) - set(arguments):
                    raise AutomationError("INVALID_ARGUMENT", "Missing or unknown tool arguments.")
                retry_id = arguments.pop("request_id", None)
                expected_version = arguments.pop("scene_version", None)
                if retry_id is not None and (not isinstance(retry_id, str) or not retry_id):
                    raise AutomationError("INVALID_ARGUMENT", "request_id must be a nonempty string.")
                if expected_version is not None and not isinstance(expected_version, str):
                    raise AutomationError("INVALID_ARGUMENT", "scene_version must be a string.")
                if name == "editor_get_status":
                    return self.status()
                if retry_id:
                    if retry_id not in self.requests:
                        raise AutomationError("REQUEST_EXPIRED", "Request is absent from this client's last 256 writes. Inspect state; do not blindly replay.")
                    payload = self.requests[retry_id]
                    if payload["tool"] != name or payload["arguments"] != arguments:
                        raise AutomationError("REQUEST_ID_REUSED", "A retry must use the original tool and arguments.")
                    self.status(allow_project_change=name in {"project_create", "project_open"})
                else:
                    status = self.status()["data"]
                    payload = {"tool": name, "arguments": arguments, "project": self.project}
                    if name not in READ_ONLY:
                        payload.update(session_id=self.session, scene_version=expected_version or status["scene_version"], request_id=uuid.uuid4().hex)
                        self.requests[payload["request_id"]] = payload
                        if len(self.requests) > 256:
                            self.requests.popitem(last=False)
                try:
                    result = self._send("/call", payload)
                except AutomationError as exc:
                    exc.request_id = payload.get("request_id")
                    raise
                if "request_id" in payload:
                    result["request_id"] = payload["request_id"]
                if result.get("ok") and name in {"project_create", "project_open"}:
                    self.project = result["data"]["project"]
                return result
            except AutomationError as exc:
                return exc.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=[*BY_NAME, "list"])
    parser.add_argument("arguments", nargs="?", default="{}", help="JSON arguments")
    parser.add_argument("--project")
    parser.add_argument("--config", help="Connection JSON file (default: ~/.tomcat/automation.json)")
    args = parser.parse_args()
    if args.tool == "list":
        from .tools import TOOLS
        result = TOOLS
    else:
        try:
            result = Client(project=args.project, config=args.config).call(args.tool, json.loads(args.arguments))
        except ValueError as exc:
            result = AutomationError("CONFIG_OR_ARGUMENT_ERROR", str(exc)).result()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not isinstance(result, dict) or result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
