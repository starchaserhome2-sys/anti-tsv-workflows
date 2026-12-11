"""Verify a work-order handoff in an Antigravity CLI model turn over native ACP."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Timer


def run(root, python, *, codex_readback=False):
    journal = root / "qualification.sqlite"
    client = subprocess.Popen(
        ["agy", "acp", "--disable-telemetry", "--app-data-dir", "tsv-acp", "--gemini-dir", ".gemini",
         "--log-file", str(root / "acp.log"), "--include-default-customizations=false"],
        cwd=root, env={**os.environ, "HOME": str(root), "USERPROFILE": str(root)},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
    )
    timer = Timer(150, client.kill)
    timer.start()

    def send(message):
        client.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        client.stdin.flush()

    def request(identifier, method, params):
        send({"id": identifier, "method": method, "params": params})
        for line in client.stdout:
            message = json.loads(line)
            if message.get("id") == identifier and "method" not in message:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']['message']}")
                return message["result"]
            if message.get("method") == "session/request_permission":
                event = message["params"]
                title = event.get("toolCall", {}).get("title", "")
                kind = "allow_once" if "open_change" in title or "tsv_liaison" in title else "reject_once"
                option = next((o for o in event["options"] if o["kind"] == kind), None)
                outcome = {"outcome": "selected", "optionId": option["optionId"]} if option else {"outcome": "cancelled"}
                send({"id": message["id"], "result": {"outcome": outcome}})
        raise RuntimeError(f"{method}: Antigravity closed or timed out.")

    try:
        version = subprocess.check_output(["agy", "--version"], text=True).strip()
        initialized = request(1, "initialize", {"protocolVersion": 1, "clientCapabilities": {},
                              "clientInfo": {"name": "tsv-check", "version": "1"}})
        session = request(2, "session/new", {
            "cwd": str(root), "mcpServers": [{"name": "tsv_liaison", "command": str(python), "env": [],
            "args": ["-m", "anti_tsv.server", "--role", "liaison", "--db", str(journal)]}],
        })
        turn = request(3, "session/prompt", {"sessionId": session["sessionId"], "prompt": [{
            "type": "text", "text": "Open a synthetic work order using only the tsv_liaison MCP open_change "
            "tool. Set case_id to native, operation_id to open, requirement to config-observer-parity-v1. "
            "Report the revision and next owner from the tool result."}]})
        with closing(sqlite3.connect(f"{journal.as_uri()}?mode=ro", uri=True)) as db:
            rows = db.execute("SELECT revision, actor, action, snapshot FROM config_parity_events "
                              "WHERE case_id='native' ORDER BY revision").fetchall()
        if len(rows) != 1 or rows[0][:3] != (1, "liaison", "open_change"):
            raise RuntimeError("Antigravity produced no matching liaison work order.")
        case = json.loads(rows[0][3])
        if (case["status"], case["next_owner"]) != ("OPEN", "developer"):
            raise RuntimeError("The observed handoff differed from the commission.")
        evidence = {"host_version": version, "surface": "Antigravity CLI ACP", "acp_version": initialized["protocolVersion"],
                "stop_reason": turn["stopReason"], "case_id": case["case_id"], "revision": case["revision"],
                "role": rows[0][1], "action": rows[0][2], "status": case["status"], "next_owner": case["next_owner"],
                "requirement_sha256": case["requirement_sha256"]}
        if codex_readback:
            from check_codex import session

            with session(root / "codex-readback", journal, ["developer"]) as codex:
                dossier = codex(journal, "developer", "read_change", {"case_id": "native"})
            if any(dossier.get(key) != value for key, value in case.items()):
                raise RuntimeError("Codex read a different work order from the one Antigravity opened.")
            if dossier["history_total"] != 1 or dossier["history"][0]["role"] != "liaison":
                raise RuntimeError("The cross-client dossier has an unexpected handoff history.")
            evidence["readback"] = {"host": subprocess.check_output(["codex", "--version"], text=True).strip(),
                                    "role": "developer", "tool": "read_change", "snapshot_fields_matched": len(case),
                                    "history_total": dossier["history_total"], "revision": dossier["revision"]}
        return evidence
    finally:
        timer.cancel()
        client.stdin.close()
        try:
            client.wait(timeout=5)
        except subprocess.TimeoutExpired:
            client.kill()
            client.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_python", type=Path, nargs="?", default=Path(sys.executable))
    parser.add_argument("--codex-readback", action="store_true", help="Reopen the exact ACP work order in Codex")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tsv-acp-", ignore_cleanup_errors=True) as workspace:
        print(json.dumps(run(Path(workspace), args.server_python.resolve(), codex_readback=args.codex_readback), indent=2))
