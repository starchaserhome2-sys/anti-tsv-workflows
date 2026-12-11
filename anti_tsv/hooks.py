"""Host hook adapters for confining a worker's MCP calls to its assigned case."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
from contextlib import closing


ROLES = ("liaison", "developer", "testops", "reviewer", "owner", "rehearsal_baseline",
         "rehearsal_lesson", "rehearsal")
SERVERS = {"tsv_" + role for role in ROLES}
METHOD = re.compile(r"[a-z_]{1,40}")
DENIAL = "This call falls outside the case or study assigned to this worker."


def identify(host, event):
    """Decode only identity and arguments. Transcripts and tool results stay private."""
    if host == "antigravity":
        call = event["toolCall"]
        name, args = call["name"], call["args"]
        session, invocation = event.get("conversationId"), call.get("id")
        if name == "call_mcp_tool":
            server = args["ServerName"]
            if server not in SERVERS:
                return None
            arguments = args.get("Arguments")
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            return server, args["ToolName"], arguments, session, invocation
    else:
        name, args = event["tool_name"], event["tool_input"]
        session = event.get("session_id")
        invocation = (event.get("extra") or {}).get("tool_call_id") if host == "hermes" else event.get("tool_use_id")
    # The eager namespace uses one underscore for both names and separators.
    for server in sorted(SERVERS, key=len, reverse=True):
        prefix = f"mcp_{server}_" if host == "antigravity" else f"mcp__{server}__"
        if name.startswith(prefix):
            return server, name[len(prefix):], args, session, invocation
    return None


def decision(host, blocked):
    if host == "antigravity":
        return {"decision": "deny", "reason": DENIAL} if blocked else {"decision": "allow"}
    if not blocked:
        return {}
    if host == "hermes":
        return {"action": "block", "message": DENIAL}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": DENIAL}}


def record(path, host, server, tool, session, invocation, case_id, study_id):
    # A missing host call ID cannot establish a distinct event. Do not invent one.
    if not all(isinstance(key, str) and key for key in (session, invocation)):
        return
    key = hashlib.sha256(json.dumps([host, session, invocation]).encode()).hexdigest()
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS observed_calls "
                   "(call_key TEXT PRIMARY KEY, host TEXT, server TEXT, tool TEXT, case_id TEXT, study_id TEXT)")
        db.execute("INSERT OR IGNORE INTO observed_calls VALUES (?, ?, ?, ?, ?, ?)",
                   (key, host, server, tool, case_id, study_id))


def handle(host, phase, event, case_id, study_id, audit):
    try:
        target = identify(host, event)
        if target is None:
            return decision(host, False) if phase == "pre" else {}
        server, tool, args, session, invocation = target
        valid = isinstance(args, dict) and isinstance(tool, str) and bool(METHOD.fullmatch(tool))
        if valid and server.startswith("tsv_rehearsal"):
            valid = bool(study_id) and args.get("study_id") == study_id
            if tool == "open_rehearsal":
                valid = valid and args.get("source_case_id") == case_id
        elif valid:
            valid = args.get("case_id") == case_id
        if phase == "pre":
            return decision(host, not valid)
        if valid:
            record(audit, host, server, tool, session, invocation, case_id,
                   study_id if server.startswith("tsv_rehearsal") else None)
    except (AttributeError, KeyError, TypeError, ValueError):
        if phase == "pre":
            return decision(host, True)
    return {}


def config(host, case_id, study_id, audit):
    def command(phase):
        args = [sys.executable, "-m", "anti_tsv.hooks", host, phase, "--case", case_id,
                "--audit", str(audit.resolve())]
        if study_id:
            args.extend(["--study", study_id])
        if sys.platform == "win32":
            # Forward slashes also survive Hermes' POSIX shlex parser on Windows.
            return subprocess.list2cmdline([a.replace(chr(92), "/") for a in args])
        return shlex.join(args)

    roles = "|".join(ROLES)
    if host == "hermes":
        return {"hooks": {name: [{"matcher": f"^mcp__tsv_({roles})__", "command": command(phase),
                                  **({"fail_closed": True} if phase == "pre" else {})}]
                          for name, phase in [("pre_tool_call", "pre"), ("post_tool_call", "post")]}}
    matcher = (f"^mcp__tsv_({roles})__" if host == "codex"
               else f"^(call_mcp_tool$|mcp_tsv_({roles})_)")
    return {"hooks" if host == "codex" else "tsv-case-assignment": {
        name: [{"matcher": matcher, "hooks": [{"type": "command", "command": command(phase),
                                               "timeout": 10}]}]
        for name, phase in [("PreToolUse", "pre"), ("PostToolUse", "post")]
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=["codex", "antigravity", "hermes"])
    parser.add_argument("phase", choices=["config", "pre", "post"])
    parser.add_argument("--case", required=True)
    parser.add_argument("--study")
    parser.add_argument("--audit", required=True, type=Path)
    args = parser.parse_args()
    ids = [args.case] if args.study is None else [args.case, args.study]
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) for value in ids):
        parser.error("Use a case and study identifier of 1 to 128 letters, digits, dots, hyphens or underscores.")
    if args.phase == "config":
        result = config(args.host, args.case, args.study, args.audit)
    else:
        try:
            event = json.load(sys.stdin)
        except (ValueError, RecursionError):
            event = {}
        result = handle(args.host, args.phase, event, args.case, args.study, args.audit)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
