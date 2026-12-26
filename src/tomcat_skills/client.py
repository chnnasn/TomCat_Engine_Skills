"""Dependency-free client for the Editor's loopback API; also usable by Skills."""
from __future__ import annotations

import argparse
from collections import OrderedDict
from copy import deepcopy
import json
import os
from pathlib import Path
import threading
import urllib.error
import urllib.request
import uuid

from .tools import BY_NAME, READ_ONLY, TOOLS, filter_tools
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
    def __init__(self, project=None, port=None, token=None, timeout=70, config=None, tool_mode=None):
        self.project, self.port, self.token = resolve_connection(project, port, token, config)
        self.url = f"http://127.0.0.1:{self.port}"
        self.timeout = timeout
        self.tool_mode = tool_mode or os.environ.get("TOMCAT_MCP_TOOL_MODE", "all")
        if self.tool_mode not in ("all", "core", "compat"):
            raise ValueError(f"Invalid tool_mode: {self.tool_mode!r}. Expected 'core', 'compat' or 'all'.")
        self.session = None
        self._features = None
        self.pending_project = None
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
        if data["protocol_version"] != 1:
            raise AutomationError("VERSION_MISMATCH", "Unsupported automation protocol.")
        if self.session is not None and self.session != data["session_id"]:
            raise AutomationError("SESSION_MISMATCH", "Editor restarted. Reconnect the client; old requests must not be replayed.")

        def same_path(a, b):
            return a == b or (bool(a and b) and os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b)))

        if self.pending_project and not data.get("project_open_pending"):
            if not data.get("project_open_error") and same_path(data["project"], self.pending_project):
                self.project = data["project"]
            self.pending_project = None
        if not allow_project_change and not self.pending_project and not same_path(data["project"], self.project):
            raise AutomationError("PROJECT_MISMATCH", "The connected Editor has a different project open.")
        if self._features is None:
            # The original 1.0.0 tag returned open metrics before capability flags existed.
            self._features = ({"project_open.async", "build.first_enabled", "player.native_resolution"}
                              if "project_open_pending" in data else set())
        self.session = data["session_id"]
        return result

    def available_tools(self, mode=None):
        """Advertise mutually supported tools filtered by mode ('core', 'compat', or 'all')."""
        with self.lock:
            capabilities = self.call("automation_get_capabilities")
            if not capabilities.get("ok"):
                return [BY_NAME["editor_get_status"], BY_NAME["automation_get_capabilities"]]
            info = capabilities["data"]
            names = set(info["tools"])
            features = self._features
            catalog = deepcopy([item for item in TOOLS if item["name"] in names])
            for item in catalog:
                schema = item["inputSchema"]
                if item["name"] == "project_open" and "project_open.async" not in features:
                    schema["properties"].pop("async", None)
                    item["description"] = "Open a saved project inside the configured workspace."
                if item["name"] == "player_set_settings" and "player.native_resolution" not in features:
                    schema["properties"].pop("native_resolution", None)
                if item["name"] == "build_set_scenes" and "build.first_enabled" not in features:
                    if "entry_scene" not in schema["required"]:
                        schema["required"].append("entry_scene")
                    schema["properties"]["entry_scene"] = {"type": "string", "pattern": "^[0-9]+$"}
                    item["description"] = "Persist the legacy explicit entry scene and ordered scenes."
                if item["name"] in {"component_add", "component_remove", "component_set", "component_configure"} and "component.by_name" not in features:
                    schema["properties"].pop("component", None)
                    if item["name"] == "component_set":
                        schema["properties"].pop("property", None)
                        if "property_id" not in schema["required"]:
                            schema["required"].append("property_id")
                    if "component_id" not in schema["required"]:
                        schema["required"].append("component_id")
            return filter_tools(catalog, mode or self.tool_mode)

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
                    if status.get("project_open_pending") and name not in {
                        "automation_get_capabilities", "engine_get_info", "capability_list",
                        "tool_search", "tool_get_schema", "job_list", "job_get_status"
                    }:
                        raise AutomationError("EDITOR_BUSY", "Wait until editor_get_status reports project_open_pending=false.")
                    if name == "build_set_scenes" and "build.first_enabled" not in self._features and "entry_scene" not in arguments:
                        raise AutomationError("INVALID_ARGUMENT", "This legacy Editor requires entry_scene.")
                    if name == "project_open" and "async" in arguments and "project_open.async" not in self._features:
                        raise AutomationError("INVALID_ARGUMENT", "This Editor does not advertise async open.")
                    if name == "player_set_settings" and "native_resolution" in arguments and "player.native_resolution" not in self._features:
                        raise AutomationError("INVALID_ARGUMENT", "This Editor does not advertise native resolution.")
                    if name in {"asset_check_text", "asset_write_text"}:
                        ext = arguments.get("extension") or Path(str(arguments.get("path", ""))).suffix
                        if ext in (".tcnav", ".tcbt", ".tcaudiobank", ".tcmotiondb", ".tcdata", ".tcvfx", ".tcpcg"):
                            try:
                                doc = json.loads(arguments["text"])
                                json.dumps(doc, allow_nan=False)
                                if not isinstance(doc, dict):
                                    raise ValueError("Expected a JSON object")
                            except (TypeError, ValueError, RecursionError) as exc:
                                raise AutomationError("INVALID_ASSET", "Expected a finite JSON object.") from exc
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
                if result.get("ok") and name == "automation_get_capabilities" and "features" in result["data"]:
                    self._features = set(result["data"]["features"])
                if "request_id" in payload:
                    result["request_id"] = payload["request_id"]
                if result.get("ok") and name in {"project_create", "project_open"}:
                    target = result["data"]["project"]
                    if result["data"].get("pending"):
                        self.pending_project = target
                    else:
                        self.project = target
                        self.pending_project = None
                return result
            except AutomationError as exc:
                return exc.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=[*BY_NAME, "list"])
    parser.add_argument("arguments", nargs="?", default="{}", help="JSON arguments")
    parser.add_argument("--project")
    parser.add_argument("--config", help="Connection JSON file (default: ~/.tomcat/automation.json)")
    parser.add_argument("--tool-mode", choices=("all", "core", "compat"), default="all",
                        help="Filter catalog output when listing tools.")
    args = parser.parse_args()
    if args.tool == "list":
        result = filter_tools(TOOLS, args.tool_mode)
    else:
        try:
            result = Client(project=args.project, config=args.config, tool_mode=args.tool_mode).call(
                args.tool, json.loads(args.arguments))
        except ValueError as exc:
            result = AutomationError("CONFIG_OR_ARGUMENT_ERROR", str(exc)).result()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not isinstance(result, dict) or result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
