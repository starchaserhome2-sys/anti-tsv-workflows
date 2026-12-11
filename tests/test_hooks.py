import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing

from anti_tsv.hooks import config, handle


def event(host, role, tool, args, call_id="call-1"):
    server = "tsv_" + role
    if host == "antigravity":
        return {"conversationId": "session", "toolCall": {
            "name": "call_mcp_tool", "id": call_id,
            "args": {"ServerName": server, "ToolName": tool, "Arguments": args}}}
    if host == "hermes":
        return {"session_id": "session", "tool_name": f"mcp__{server}__{tool}",
                "tool_input": args, "extra": {"tool_call_id": call_id}}
    return {"session_id": "session", "tool_name": f"mcp__{server}__{tool}",
            "tool_input": args, "tool_use_id": call_id}


class HookContracts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.audit = Path(tmp.name) / "audit.sqlite"

    def test_three_hosts_reject_cross_case_using_their_native_decision(self):
        for host, expected in [("codex", "permissionDecision"), ("hermes", "block"),
                               ("antigravity", "deny")]:
            with self.subTest(host=host):
                denied = event(host, "liaison", "open_change", {"case_id": "someone-else"})
                result = handle(host, "pre", denied, "assigned", None, self.audit)
                self.assertIn(expected, json.dumps(result))
                allowed = event(host, "liaison", "open_change", {"case_id": "assigned"})
                self.assertEqual(handle(host, "pre", allowed, "assigned", None, self.audit),
                                 {"decision": "allow"} if host == "antigravity" else {})
        self.assertFalse(self.audit.exists())

    def test_study_and_evidence_source_are_both_scoped(self):
        for host in ["hermes", "codex", "antigravity"]:
            for tool, args in [("read_trial", {"study_id": "other"}),
                               ("open_rehearsal", {"study_id": "trial", "source_case_id": "other"})]:
                with self.subTest(host=host, tool=tool):
                    self.assertIn("outside", json.dumps(handle(
                        host, "pre", event(host, "rehearsal", tool, args), "source", "trial", self.audit)))
            for role in ["rehearsal_baseline", "rehearsal_lesson"]:
                result = handle(host, "pre", event(host, role, "read_trial", {"study_id": "trial"}),
                                "source", "trial", self.audit)
                self.assertNotIn("outside", json.dumps(result))

    def test_unrelated_antigravity_calls_keep_host_policy_and_never_log(self):
        e = {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "unrelated"}}}
        self.assertEqual(handle("antigravity", "pre", e, "a", None, self.audit), {"decision": "allow"})
        self.assertEqual(handle("antigravity", "post", e, "a", None, self.audit), {})
        self.assertFalse(self.audit.exists())

    def test_duplicate_post_event_retains_only_whitelisted_fields_in_subprocess(self):
        for host in ["codex", "hermes", "antigravity"]:
            e = event(host, "reviewer", "review_candidate", {"case_id": "work", "rationale": "PRIVATE-MARKER"})
            e["transcript_path"] = "PRIVATE-MARKER"
            for _ in range(2):
                run = subprocess.run([sys.executable, "-m", "anti_tsv.hooks", host, "post",
                                      "--case", "work", "--audit", str(self.audit)],
                                     input=json.dumps(e), text=True, capture_output=True, timeout=10, check=True)
                self.assertEqual(json.loads(run.stdout), {})
        with closing(sqlite3.connect(self.audit)) as db:
            rows = db.execute("SELECT host, server, tool, case_id FROM observed_calls ORDER BY host").fetchall()
        self.assertEqual(rows, [(host, "tsv_reviewer", "review_candidate", "work")
                                for host in ["antigravity", "codex", "hermes"]])
        self.assertNotIn(b"PRIVATE-MARKER", self.audit.read_bytes())

    def test_eager_antigravity_and_string_arguments(self):
        e = event("antigravity", "developer", "submit_candidate", '{"case_id":"other"}')
        self.assertEqual(handle("antigravity", "pre", e, "work", None, self.audit)["decision"], "deny")
        e["toolCall"].update(name="mcp_tsv_developer_submit_candidate", args={"case_id": "work"})
        self.assertEqual(handle("antigravity", "pre", e, "work", None, self.audit)["decision"], "allow")

    def test_config_points_to_both_adapters_and_pins_assignment(self):
        for host in ["codex", "hermes", "antigravity"]:
            published = json.dumps(config(host, "work-7", "trial-9", self.audit))
            self.assertEqual(published.count("anti_tsv.hooks"), 2)
            self.assertEqual(published.count("--case work-7"), 2)
            self.assertIn("--study trial-9", published)
