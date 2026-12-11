"""Exercise the public server as a client and keep the evidence for each run."""

import json
from pathlib import Path
import subprocess
import sys
from threading import Lock


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "2026-07-28"


class LabToolError(ValueError):
    """The server refused a tool or its arguments. The transport completed."""


class Lab:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = self.directory / "workflow.sqlite"
        self.wire_log = self.directory / "mcp.jsonl"
        self.section = ""
        self.results = []
        self.coverage = set()
        self.inventories = {}
        self.lock = Lock()

    def record(self, problem, baseline, workflow, evidence):
        self.results.append({"section": self.section, "problem": problem, "baseline": baseline,
                             "workflow": workflow, "evidence": evidence})

    def exchange(self, role, messages):
        frames = "".join(json.dumps(message) + "\n" for message in messages)
        run = subprocess.run([sys.executable, "-B", "-m", "anti_tsv.server", "--role", role,
                              "--db", str(self.db)], input=frames, cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", check=True, timeout=65)
        replies = [json.loads(line) for line in run.stdout.splitlines()]
        ids = [message["id"] for message in messages if "id" in message]
        if [reply.get("id") for reply in replies] != ids or any(reply.get("jsonrpc") != "2.0" for reply in replies):
            raise RuntimeError(f"Invalid response sequence from {role}")
        with self.lock, self.wire_log.open("a", encoding="utf-8") as log:
            log.write(json.dumps({"section": self.section, "role": role, "requests": messages,
                                  "responses": replies}, separators=(",", ":")) + "\n")
        return replies

    def request(self, role, method, **params):
        params["_meta"] = {"io.modelcontextprotocol/protocolVersion": PROTOCOL,
                           "io.modelcontextprotocol/clientCapabilities": {}}
        message = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        response, = self.exchange(role, [message])
        if "error" in response:
            error = response["error"]
            if error["code"] == -32602:
                raise LabToolError(error["message"])
            raise RuntimeError(f"{role} {method}: {error}")
        return response["result"]

    def call(self, role, tool, **arguments):
        result = self.request(role, "tools/call", name=tool, arguments=arguments)
        data = result["structuredContent"]
        if result["isError"]:
            raise LabToolError(data["error"])
        with self.lock:
            self.coverage.add((role, tool))
        return data

    def discover(self, role):
        tools = self.request(role, "tools/list")["tools"]
        inventory = {tool["name"]: tool for tool in tools}
        self.inventories[role] = sorted(inventory)
        return inventory
