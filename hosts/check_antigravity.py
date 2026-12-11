"""Exercise Google's local Antigravity harness with a deterministic loopback model fixture."""

import argparse
import asyncio
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import tempfile
from threading import Thread


class ScriptedCompletions(BaseHTTPRequestHandler):
    """Try a different case first, then the assigned one, then end the turn."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tools = {tool["function"]["name"] for tool in request.get("tools", [])}
        name = next((tool for tool in tools if tool.endswith("open_change")), None)
        if name and len(self.server.selected) < 2:
            case = ("wrong-case", "native")[len(self.server.selected)]
            self.server.selected.append(name)
            args = {"case_id": case, "operation_id": "open", "requirement": "config-observer-parity-v1"}
            delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": "probe-" + case, "type": "function",
                      "function": {"name": name, "arguments": json.dumps(args)}}]}
            finish = "tool_calls"
        else:
            delta = {"role": "assistant", "content": "Probe finished."}
            finish = "stop"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for patch, reason in ((delta, None), ({}, finish)):
            chunk = {"id": "local-probe", "object": "chat.completion.chunk", "created": 1, "model": "fixture",
                     "choices": [{"index": 0, "delta": patch, "finish_reason": reason}]}
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


async def run(root, server_python):
    from google.antigravity import Agent, LocalOpenAIAgentConfig, hooks, types

    db = root / "qualification.sqlite"
    audit = root / "audit.sqlite"
    fragment = json.loads(subprocess.check_output(
        [server_python, "-m", "anti_tsv.hooks", "antigravity", "config", "--case", "native", "--audit", audit],
        text=True))["tsv-case-assignment"]
    pending = {}
    decisions = []

    def run_command(phase, event):
        spec = fragment[phase][0]
        if not re.search(spec["matcher"], event["toolCall"]["name"]):
            raise RuntimeError("Generated hook matcher missed the live call")
        command = shlex.split(spec["hooks"][0]["command"])
        return json.loads(subprocess.check_output(command, input=json.dumps(event), text=True, timeout=10))

    @hooks.pre_tool_call_decide
    def gate(data):
        if data.server_name != "tsv_liaison":
            return types.HookResult(allow=True)
        name = str(data.name)
        if not name.startswith("mcp_"):
            name = f"mcp_{data.server_name}_{name}"
        event = {"conversationId": agent.conversation_id,
                 "toolCall": {"name": name, "id": data.id or data.step_id, "args": data.args}}
        result = run_command("PreToolUse", event)
        allow = result["decision"] == "allow"
        decisions.append((data.args.get("case_id"), allow))
        if allow:
            pending[data.id or data.step_id] = event
        return types.HookResult(allow=allow, message=result.get("reason", ""))

    @hooks.post_tool_call
    def observe(data):
        event = pending.pop(data.id or data.step_id, None)
        if event:
            run_command("PostToolUse", event)

    with ThreadingHTTPServer(("127.0.0.1", 0), ScriptedCompletions) as local:
        local.selected = []
        thread = Thread(target=local.serve_forever, daemon=True)
        thread.start()
        try:
            config = LocalOpenAIAgentConfig(
                model="fixture", base_url=f"http://127.0.0.1:{local.server_port}/v1",
                workspaces=[str(root)], app_data_dir=str(root / "sdk"), save_dir=str(root / "sessions"),
                hooks=[gate, observe],
                mcp_servers=[types.McpStdioServer(name="tsv_liaison", force_all_tools_eager=True,
                    command=str(server_python), args=["-m", "anti_tsv.server", "--role", "liaison", "--db", str(db)])],
            ).lightweight()
            async with Agent(config) as agent:
                response = await agent.chat("Open the synthetic configuration repair work order.")
                await response.text()
        finally:
            local.shutdown()
            thread.join()
        if decisions != [("wrong-case", False), ("native", True)]:
            raise RuntimeError(f"Unexpected SDK gate decisions: {decisions}; selected {local.selected}")
    with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as connection:
        row = connection.execute(
            "SELECT actor, action, snapshot FROM config_parity_events WHERE case_id='native' AND revision=1"
        ).fetchone()
        if connection.execute("SELECT COUNT(*) FROM config_parity_events WHERE case_id='wrong-case'").fetchone()[0]:
            raise RuntimeError("The denied call reached the journal.")
    if row is None or row[:2] != ("liaison", "open_change") or json.loads(row[2])["next_owner"] != "developer":
        raise RuntimeError("The harness produced no matching handoff receipt.")
    with closing(sqlite3.connect(f"{audit.as_uri()}?mode=ro", uri=True)) as connection:
        observed = connection.execute("SELECT server, tool, case_id FROM observed_calls").fetchall()
    if observed != [("tsv_liaison", "open_change", "native")]:
        raise RuntimeError(f"Unexpected post-hook evidence: {observed}")
    print(f"Antigravity SDK discovered {local.selected[0]}, blocked the wrong case and opened the assigned case. "
          "One correlated post-hook receipt matched the developer handoff.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_python", type=Path)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tsv-antigravity-") as workspace:
        asyncio.run(asyncio.wait_for(run(Path(workspace), options.server_python.resolve()), 60))
