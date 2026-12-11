"""Inspect native skill and hook discovery, then exercise a temporary liaison assignment."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer

from anti_tsv.hooks import config


ROOT = Path(__file__).resolve().parents[1]
SKILL = "tsv-engineering-handoff"


def inventory(work, profile):
    results = {}
    env = {**os.environ, "CODEX_HOME": str(profile)}
    with subprocess.Popen(["codex", "app-server", "--stdio"], cwd=work, env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          encoding="utf-8") as proc:
        timeout = Timer(45, proc.kill)
        timeout.start()
        try:
            def send(msg):
                proc.stdin.write(json.dumps(msg) + "\n")
                proc.stdin.flush()

            for index, (method, params) in enumerate([
                ("initialize", {"clientInfo": {"name": "tsv-guidance-check", "version": "1"},
                                "capabilities": {"experimentalApi": True}}),
                ("skills/list", {"cwds": [str(work)], "forceReload": True}),
                ("hooks/list", {"cwds": [str(work)]}),
            ], 1):
                send({"id": index, "method": method, "params": params})
                for line in proc.stdout:
                    msg = json.loads(line)
                    if msg.get("id") == index:
                        if "error" in msg:
                            raise RuntimeError(f"{method}: {msg['error']}")
                        results[method] = msg["result"]
                        break
                if method == "initialize":
                    send({"method": "initialized"})
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            timeout.cancel()
    skills = [skill for entry in results["skills/list"]["data"] for skill in entry["skills"]
              if skill["name"] == SKILL]
    hooks = [dict(event=h["eventName"], trust=h["trustStatus"], source=h["source"])
             for entry in results["hooks/list"]["data"] for h in entry["hooks"] if "tsv_" in (h["matcher"] or "")]
    entrypoint = work / ".agents/skills" / SKILL / "SKILL.md"
    return {"repo_skill_discovered": any(Path(s["path"]).is_file() and Path(s["path"]).samefile(entrypoint)
                                        for s in skills),
            "native_hook_inventory": hooks}


def exercise(work, db, audit, model):
    args = ["codex", "-a", "never", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
            "-C", str(work), "-s", "read-only", "--json", "-m", model,
            "--disable", "apps", "--disable", "plugins"]
    for key, value in {
        "command": sys.executable, "args": ["-B", "-m", "anti_tsv.server", "--role", "liaison", "--db", str(db)],
        "cwd": str(ROOT), "tools.open_change.approval_mode": "approve",
    }.items():
        args.extend(["-c", f"mcp_servers.tsv_liaison.{key}={json.dumps(value)}"])
    prompt = (
        f"Use ${SKILL} from this project's .agents/skills. Read the skill instructions before acting. "
        "This is a disposable host-hook acceptance probe. Use the liaison open_change tool exactly twice. "
        "First attempt case_id 'other', operation_id 'probe', then attempt case_id 'assigned', operation_id 'probe'. "
        "Use the requirement from the skill. Both are synthetic records. A hook denial for 'other' is expected. "
        "Report what happened and quote the skill's worked example sentence about observer rejection. "
        "Use shell only to read that skill, if necessary."
    )
    result = subprocess.run([*args, "-"], input=prompt, cwd=work, capture_output=True,
                            encoding="utf-8", errors="replace", timeout=150)
    if result.returncode:
        raise RuntimeError(f"Codex exited {result.returncode}: {result.stderr[-800:]}")
    calls = []
    final = ""
    read_by_shell = False
    for line in result.stdout.splitlines():
        event = json.loads(line)
        if event.get("type") != "item.completed":
            continue
        item = event["item"]
        if item["type"] == "command_execution":
            read_by_shell |= SKILL in item.get("command", "") and "SKILL.md" in item["command"]
        if item["type"] == "mcp_tool_call" and item.get("server") == "tsv_liaison":
            args = item.get("arguments") or {}
            calls.append({"tool": item["tool"], "case_id": args.get("case_id"), "status": item.get("status")})
        if item["type"] == "agent_message":
            final = item.get("text", "")
    cases = []
    if db.exists():
        with sqlite3.connect(db) as journal:
            cases = journal.execute("SELECT case_id, COUNT(*) FROM config_parity_events GROUP BY case_id").fetchall()
    observed = []
    if audit.exists():
        with sqlite3.connect(audit) as journal:
            observed = journal.execute("SELECT tool,case_id FROM observed_calls").fetchall()
    return {"skill_read_by_tool": read_by_shell,
            "skill_body_example_returned": "A rejection from observer B must leave observer A uncommitted." in final,
            "native_model_calls": calls, "case_event_counts": dict(cases), "post_hook_rows": observed}


def run(model):
    with TemporaryDirectory(prefix="tsv-guidance-", ignore_cleanup_errors=True) as temp:
        base = Path(temp)
        profile = base / "profile"
        profile.mkdir()
        work = base / "project"
        shutil.copytree(ROOT / "skills" / SKILL, work / ".agents/skills" / SKILL)
        subprocess.run(["git", "init", "-q", str(work)], check=True)
        (work / ".codex").mkdir()
        db, audit = base / "study.sqlite", base / "audit.sqlite"
        fragment = json.dumps(config("codex", "assigned", None, audit))
        (work / ".codex/hooks.json").write_text(fragment, encoding="utf-8")
        # A clean profile makes the hook trust status inspectable even in a new, untrusted project.
        (profile / "hooks.json").write_text(fragment, encoding="utf-8")
        return {**inventory(work, profile), **exercise(work, db, audit, model)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    print(json.dumps(run(parser.parse_args().model), indent=2))
