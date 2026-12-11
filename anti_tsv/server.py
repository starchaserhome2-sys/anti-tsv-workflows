"""Local, tools-only MCP server over newline-delimited UTF-8 stdio.

Modern requests carry their own metadata. Legacy initialization state belongs
only to this stdio process. The change journal belongs to the dispatch layer.
"""

import argparse
from collections import deque
import json
from pathlib import Path
import sqlite3
import sys
from time import monotonic

from . import change, rehearsal
from .contracts import validate


CURRENT = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18")
VERSIONS = [CURRENT, *LEGACY]
PREFIX = "io.modelcontextprotocol/"
MAX_FRAME = 64 * 1024
CALLS_PER_MINUTE = 120


QUALIFICATION_ROLES = ("liaison", "developer", "testops", "reviewer", "owner")
REHEARSAL_ROLES = ("rehearsal", "rehearsal-baseline", "rehearsal-lesson")
ROLES = (*QUALIFICATION_ROLES, *REHEARSAL_ROLES)


def allows(allowed, role):
    if allowed is None:
        return True
    if isinstance(allowed, str):
        return allowed == role
    return role in allowed


class WireError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.body = {"code": code, "message": message}
        if data is not None:
            self.body["data"] = data


def invalid(message):
    return WireError(-32602, message)


def tool_result(value, failed=False):
    return {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=True)}],
            "structuredContent": value, "isError": failed}


def is_identity(value):
    return isinstance(value, dict) and all(isinstance(value.get(k), str) for k in ("name", "version"))


class StdioPeer:
    def __init__(self, db, role, *, profile=None):
        """An application may supply its trusted local verifier and rehearsal suite."""
        self.db = db
        self.role = role
        self.profile = profile
        self.identity = {"name": f"anti-tsv-{role}", "version": "0.1.0"}
        self.legacy_version = None
        self.ready = False
        self.call_times = deque()
        if role not in ROLES:
            raise ValueError("Unknown workflow role")
        if role in REHEARSAL_ROLES:
            service, catalog = rehearsal, rehearsal.TOOL_CATALOG
        else:
            service, catalog = change, change.tool_catalog(profile)
        self.dispatch = service.dispatch
        self.tools = {
            name: {"name": name, "description": description, "inputSchema": schema,
                   "outputSchema": {"type": "object"}}
            for name, (allowed, description, schema) in sorted(catalog.items())
            if allows(allowed, role)
        }

    def call(self, params):
        name = params.get("name")
        args = params.get("arguments", {})
        if not isinstance(name, str) or not isinstance(args, dict):
            raise invalid("tools/call requires a tool name and an arguments object")
        if name not in self.tools:
            raise invalid("Unknown tool for this role")
        now = monotonic()
        while self.call_times and self.call_times[0] <= now - 60:
            self.call_times.popleft()
        if len(self.call_times) >= CALLS_PER_MINUTE:
            return tool_result({"error": "Tool call limit reached. Retry in one minute."}, True)
        self.call_times.append(now)
        try:
            validate(args, self.tools[name]["inputSchema"])
            result = self.dispatch(self.db, self.role, name, args, profile=self.profile)
        except ValueError as error:
            return tool_result({"error": str(error)}, True)
        except (sqlite3.Error, OSError):
            raise WireError(-32603, "The local workflow journal is unavailable") from None
        return tool_result(result)

    def request(self, method, params):
        meta = params.get("_meta", {})
        if not isinstance(meta, dict):
            raise invalid("_meta must be an object")
        version_key = PREFIX + "protocolVersion"
        caps_key = PREFIX + "clientCapabilities"
        modern = version_key in meta or caps_key in meta
        if method == "initialize" and not modern:
            version = params.get("protocolVersion")
            if not isinstance(version, str) or not isinstance(params.get("capabilities"), dict):
                raise invalid("initialize requires protocolVersion and capabilities")
            if not is_identity(params.get("clientInfo")):
                raise invalid("initialize requires clientInfo with name and version")
            if self.legacy_version is not None:
                raise invalid("This stdio connection already initialized")
            self.legacy_version = version if version in LEGACY else LEGACY[0]
            return {"protocolVersion": self.legacy_version, "capabilities": {"tools": {}},
                    "serverInfo": self.identity}
        if modern:
            version = meta.get(version_key)
            if not isinstance(version, str) or not isinstance(meta.get(caps_key), dict):
                raise invalid("Each modern request requires a protocol version and client capabilities")
            if version != CURRENT:
                raise WireError(-32022, "Unsupported protocol version",
                                {"supported": VERSIONS, "requested": version})
            if PREFIX + "clientInfo" in meta and not is_identity(meta[PREFIX + "clientInfo"]):
                raise invalid("clientInfo requires name and version")
        elif self.legacy_version is None or (not self.ready and method != "ping"):
            raise invalid("Provide modern request metadata or complete legacy initialization")

        if modern and method == "server/discover":
            result = {"supportedVersions": VERSIONS, "capabilities": {"tools": {}}}
        elif method == "tools/list":
            if "cursor" in params:
                raise invalid("Unknown cursor. The tool list fits on a single page.")
            result = {"tools": list(self.tools.values())}
        elif method == "tools/call":
            result = self.call(params)
        elif not modern and method == "ping":
            return {}
        else:
            raise WireError(-32601, "Method not found")
        if modern:
            result["resultType"] = "complete"
            result["_meta"] = {PREFIX + "serverInfo": self.identity}
            if method in ("server/discover", "tools/list"):
                result.update(ttlMs=0, cacheScope="private")
        return result

    def handle(self, message):
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            raise WireError(-32600, "Expected a JSON-RPC 2.0 request object")
        method = message.get("method")
        if not isinstance(method, str) or "result" in message or "error" in message:
            raise WireError(-32600, "Expected a request method")
        if "id" not in message:
            # Notifications never receive a response or invoke a business tool.
            if method == "notifications/initialized" and self.legacy_version:
                self.ready = True
            return None
        if type(message["id"]) not in (int, str):
            raise WireError(-32600, "Request ID must be a string or integer")
        params = message.get("params", {})
        if not isinstance(params, dict):
            raise invalid("params must be an object")
        return {"jsonrpc": "2.0", "id": message["id"], "result": self.request(method, params)}


def reject_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def serve(peer, reader, writer):
    while line := reader.readline(MAX_FRAME + 1):
        request_id = None
        try:
            if len(line) > MAX_FRAME:
                while line and not line.endswith(b"\n"):
                    line = reader.readline(MAX_FRAME + 1)
                raise WireError(-32600, "Frame exceeds 65536 bytes")
            try:
                message = json.loads(line.decode("utf-8"), parse_constant=reject_constant)
            except (ValueError, RecursionError):
                raise WireError(-32700, "Invalid JSON or UTF-8") from None
            if isinstance(message, dict) and type(message.get("id")) in (int, str):
                request_id = message["id"]
            response = peer.handle(message)
        except WireError as error:
            response = {"jsonrpc": "2.0", "id": request_id, "error": error.body}
        if response is not None:
            writer.write(json.dumps(response, allow_nan=False).encode("ascii") + b"\n")
            writer.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--db", type=Path, required=True)
    options = parser.parse_args()
    try:
        serve(StdioPeer(options.db, options.role), sys.stdin.buffer, sys.stdout.buffer)
    except BrokenPipeError:
        return


if __name__ == "__main__":
    main()
