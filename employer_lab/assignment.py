"""A release worker pastes yesterday's case ID; a host redelivers a post event."""

from contextlib import closing
import json
import sqlite3
import subprocess
import sys

from .runner import LabToolError, ROOT


def host_event(host, arguments, server="tsv_liaison", tool="open_change"):
    """Three recordings of the same synthetic liaison call in different client formats."""
    if host == "antigravity":
        return {"conversationId": "release-shift", "toolCall": {
            "id": "open-1", "name": "call_mcp_tool",
            "args": {"ServerName": server, "ToolName": tool, "Arguments": arguments}}}
    event = {"session_id": "release-shift", "tool_name": f"mcp__{server}__{tool}",
             "tool_input": arguments}
    if host == "codex":
        event["tool_use_id"] = "open-1"
    else:
        event["extra"] = {"tool_call_id": "open-1"}
    return event


def invoke_hook(host, phase, event, assignment, audit, study=None):
    command = [sys.executable, "-B", "-m", "anti_tsv.hooks", host, phase,
               "--case", assignment, "--audit", str(audit)]
    if study is not None:
        command.extend(["--study", study])
    run = subprocess.run(command,
                         cwd=ROOT, input=json.dumps(event), text=True, encoding="utf-8",
                         capture_output=True, timeout=15, check=True)
    return json.loads(run.stdout)


def may_dispatch(host, decision):
    if host == "antigravity":
        return decision["decision"] == "allow"
    if host == "codex":
        return decision.get("hookSpecificOutput", {}).get("permissionDecision") != "deny"
    return decision.get("action") != "block"


def run(lab):
    wrong = {"case_id": "yesterdays-rollout", "operation_id": "open",
             "requirement": "config-observer-parity-v1"}
    # A bare dispatcher checks role authority, but has no knowledge of the worker's assignment.
    lab.call("liaison", "open_change", **wrong)
    misplaced = lab.call("developer", "read_change", case_id=wrong["case_id"])
    if misplaced["status"] != "OPEN":
        raise RuntimeError("The unguarded dispatcher did not reproduce the misplaced order")

    audit = lab.directory / "hook-audit.sqlite"
    rows = []
    raw_delivery_log = []
    study_decisions = []
    private_marker = "synthetic internal shift note"
    for host in ("codex", "antigravity", "hermes"):
        assigned = f"assigned-{host}"
        wrong_id = f"previous-{host}"
        denied = invoke_hook(host, "pre", host_event(host, {**wrong, "case_id": wrong_id}), assigned, audit)
        if may_dispatch(host, denied):
            raise RuntimeError(f"{host} failed to deny the pasted case ID")
        try:
            lab.call("developer", "read_change", case_id=wrong_id)
        except LabToolError as error:
            if "Unknown case" not in str(error):
                raise
        else:
            raise RuntimeError("A refused pre-hook operation left a work order")

        arguments = {**wrong, "case_id": assigned}
        event = host_event(host, arguments)
        allowed = invoke_hook(host, "pre", event, assigned, audit)
        if not may_dispatch(host, allowed):
            raise RuntimeError(f"{host} blocked the assigned work order")
        result = lab.call("liaison", "open_change", **arguments)
        event["transcript_note"] = private_marker
        # Host delivery can retry after losing an acknowledgement.
        for _ in range(2):
            raw_delivery_log.append(json.dumps(event))
            invoke_hook(host, "post", event, assigned, audit)
        rows.append({"host": host, "denied_case": wrong_id, "pre_decision": denied,
                     "accepted_case": result["case_id"], "next_owner": result["next_owner"]})
        # An old study form can retain a different source case even with the right study ID.
        for study_id, source_id, should_allow in [
                ("last-study", assigned, False), ("this-study", wrong_id, False), ("this-study", assigned, True)]:
            study_args = {"study_id": study_id, "source_case_id": source_id, "lesson": "Check the observer votes.",
                          "assessor": "Synthetic release worker"}
            study_event = host_event(host, study_args, "tsv_rehearsal", "open_rehearsal")
            decision = invoke_hook(host, "pre", study_event, assigned, audit, "this-study")
            if may_dispatch(host, decision) != should_allow:
                raise RuntimeError(f"{host} did not bind the lesson to both its assigned case and study")
            study_decisions.append({"host": host, "study": study_id, "source": source_id, "decision": decision})
    with closing(sqlite3.connect(audit)) as db:
        observed = db.execute("SELECT host, case_id, tool FROM observed_calls ORDER BY host").fetchall()
    expected = sorted((row["host"], row["accepted_case"], "open_change") for row in rows)
    if observed != expected or private_marker.encode() in audit.read_bytes():
        raise RuntimeError("The audit retained duplicate or private host data, or lost an allowed call")

    lab.record("A worker opens a case outside this shift's assignment",
               f"The unguarded liaison opened {misplaced['case_id']}. The developer found it at revision 1.",
               "All three pre-hook adapters refused the wrong case ID and allowed the assigned work order.",
               {"unguarded_case": misplaced["case_id"], "host_decisions": rows})
    lab.record("A retried post event duplicates the audit and copies the shift note",
               f"A log of raw host events kept {len(raw_delivery_log)} entries for three calls, including their notes.",
               f"The post hooks received six deliveries for three allowed calls and retained {len(observed)} receipts.",
               {"raw_log_rows": len(raw_delivery_log), "raw_log_keeps_note": private_marker in json.dumps(raw_delivery_log),
                "audit_rows": observed, "audit_keeps_note": False, "database": audit.name})
    lab.record("A copied rehearsal form attributes the lesson to another repair",
               "A form with the correct study name still contains yesterday's source case.",
               "All three pre-hook adapters checked both identifiers before the form could be dispatched.",
               {"stage": "pre-dispatch only", "decisions": study_decisions})
