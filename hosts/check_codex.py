"""Exercise a role handoff through the native Codex app-server without a model turn."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Timer

from anti_tsv.demo import perform
from config import configuration


@contextmanager
def session(root, db, roles):
    root.mkdir()
    configs = [configuration("codex", role, db, sys.executable) for role in roles]
    (root / "config.toml").write_text("\n\n".join(configs), encoding="utf-8")
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"], env={**os.environ, "CODEX_HOME": str(root)},
        cwd=tempfile.gettempdir(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, encoding="utf-8",
    ) as proc:
        timeout = Timer(90, proc.kill)
        timeout.start()
        try:
            def send(message):
                proc.stdin.write(json.dumps(message) + "\n")
                proc.stdin.flush()

            def request(identifier, method, params):
                send({"id": identifier, "method": method, "params": params})
                for line in proc.stdout:
                    message = json.loads(line)
                    if message.get("id") == identifier:
                        if "error" in message:
                            raise RuntimeError(f"{method}: {message['error']}")
                        return message["result"]
                raise RuntimeError(f"Codex closed or timed out during {method}")

            request(1, "initialize", {"clientInfo": {"name": "tsv-host-check", "version": "1"},
                                      "capabilities": {"experimentalApi": True}})
            send({"method": "initialized"})
            thread = request(2, "thread/start", {"ephemeral": True, "cwd": tempfile.gettempdir()})
            thread_id = thread["thread"]["id"]
            number = 3
            for role in roles:
                listed = request(number, "mcpServerStatus/list", {"threadId": thread_id, "serverName": "tsv_" + role})
                number += 1
                endpoint = next(item for item in listed["data"] if item["name"] == "tsv_" + role)
                if "read_change" not in endpoint["tools"]:
                    raise RuntimeError(f"Missing {role} inventory")

            def call(_database, role, tool, args):
                nonlocal number
                result = request(number, "mcpServer/tool/call", {
                    "threadId": thread_id, "server": "tsv_" + role, "tool": tool, "arguments": args,
                })
                number += 1
                if result.get("isError"):
                    raise RuntimeError(f"{tool}: {result['content']}")
                return result["structuredContent"]

            yield call
        finally:
            timeout.cancel()
            proc.stdin.close()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def run(root):
    db = root / "qualification.sqlite"
    roles = ["liaison", "developer", "testops", "reviewer", "owner"]
    with session(root / "first", db, roles) as original:
        def route(database, role, tool, arguments):
            if tool == "read_change":
                with session(root / "second", db, ["developer"]) as fresh:
                    return fresh(database, role, tool, arguments)
            return original(database, role, tool, arguments)

        return perform(db, "native", call=route, client="codex app-server", protocol="host-negotiated stdio")


if __name__ == "__main__":
    # Codex helpers on Windows can keep a handle to the empty temp directory
    # briefly after stdin closes. All probe state stays under this directory.
    with tempfile.TemporaryDirectory(prefix="tsv-codex-", ignore_cleanup_errors=True) as workspace:
        print(json.dumps(run(Path(workspace)), indent=2))
