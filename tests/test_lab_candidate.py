"""Exercise the employer's edit, the local verifier and real role-bound handoffs."""

from hashlib import sha256
import json
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from anti_tsv.verifier import FIXTURE
from employer_lab.candidate import _run_local, evaluate
from employer_lab.runner import Lab


class CandidateLabTests(TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.source = Path(workspace.name) / "my-edit.py"
        self.lab = Lab(Path(workspace.name) / "run")
        self.repair = (FIXTURE / "repair.py").read_bytes()

    def read(self, filename):
        return json.loads((self.lab.directory / filename).read_text(encoding="utf-8"))

    def test_real_payload_regression_returns_check_details_and_trace_differences(self):
        edit = self.repair.replace(b"commit_configuration_update(deepcopy(staged))",
                                   b"commit_configuration_update(deepcopy(previous))")
        self.assertNotEqual(edit, self.repair)
        self.source.write_bytes(edit)
        result = evaluate(self.lab, self.source)
        self.assertEqual((result["verdict"], result["disposition"], result["next_owner"]),
                         ("FAIL", "RETURNED", "developer"))
        self.assertTrue(result["failed_checks"][0]["detail"])
        mismatch = next(t for t in result["trace_mismatches"] if t["case"] == "accepted-two")
        delta = mismatch["differences"]["first_event"]
        self.assertNotEqual(delta["expected"], delta["observed"])
        local = self.read(result["local_verifier_file"])["receipt"]
        evidence = self.read(result["evidence_file"])
        self.assertEqual(evidence["verification"]["origin"], "local-testops-runner")
        self.assertEqual(evidence["verification"]["traces"], local["traces"])
        self.assertEqual(evidence["review"]["recommendation"], "return")
        self.assertEqual(evidence["decision"], "return")

    def test_only_submitted_bytes_are_qualified_when_original_changes(self):
        edit = self.repair.replace(b"committed = []", b"committed = list()")
        self.assertNotEqual(edit, self.repair)
        self.source.write_bytes(edit)
        tool_call = self.lab.call

        def edit_again(role, tool, **arguments):
            dossier = tool_call(role, tool, **arguments)
            if tool == "submit_candidate":
                self.source.write_bytes(b"invalid python (")
            return dossier

        with patch.object(self.lab, "call", side_effect=edit_again):
            result = evaluate(self.lab, self.source)
        self.assertNotEqual(self.source.read_bytes(), edit)
        self.assertEqual((self.lab.directory / result["candidate_file"]).read_bytes(), edit)
        self.assertEqual(result["candidate_sha256"], sha256(edit).hexdigest())
        self.assertEqual((result["verdict"], result["disposition"]), ("PASS", "ACCEPTED"))
        self.assertEqual((result["checks"], result["traces"]),
                         ({"passed": 7, "total": 7}, {"passed": 6, "total": 6}))
        current = self.lab.call("owner", "read_change", case_id=result["case_id"])
        self.assertEqual(current["verification"]["candidate_sha256"], result["candidate_sha256"])
        self.assertEqual(current["verification"]["verifier_sha256"], result["verifier_sha256"])

    def test_incomplete_source_retains_both_diagnostic_and_unresolved_mcp_record(self):
        self.source.write_bytes(b"from config_contract import (")
        result = evaluate(self.lab, self.source)
        self.assertEqual((result["verdict"], result["disposition"], result["next_owner"]),
                         ("UNRESOLVED", "UNRESOLVED", "testops"))
        local = self.read(result["local_verifier_file"])
        self.assertEqual(local["exit_code"], 2)
        self.assertIn("without a complete receipt", local["receipt"]["reason"])
        self.assertEqual(result["reason"], local["receipt"]["reason"])
        evidence = self.read(result["evidence_file"])
        self.assertEqual(evidence["verification"]["outcome"], "UNRESOLVED")
        self.assertIsNone(evidence["decision"])

    def test_cli_timeout_on_known_passing_bytes_cannot_earn_approval(self):
        self.source.write_bytes(self.repair)
        with patch("employer_lab.candidate.run", side_effect=TimeoutExpired("testops", 60)):
            result = evaluate(self.lab, self.source)
        self.assertEqual((result["verdict"], result["workflow_status"], result["next_owner"]),
                         ("UNRESOLVED", "SUBMITTED", "testops"))
        self.assertIsNone(self.read(result["local_verifier_file"])["receipt"])
        self.assertIsNone(self.read(result["evidence_file"])["decision"])

    def test_two_passing_verdicts_with_different_suite_identities_cannot_earn_approval(self):
        self.source.write_bytes(self.repair)

        def different_suite(db, source):
            execution = _run_local(db, source)
            execution["receipt"]["verifier_sha256"] = "0" * 64
            return execution

        with patch("employer_lab.candidate._run_local", side_effect=different_suite):
            result = evaluate(self.lab, self.source)
        self.assertEqual((result["verdict"], result["disposition"]), ("UNRESOLVED", "UNRESOLVED"))
        evidence = self.read(result["evidence_file"])
        self.assertEqual(evidence["verification"]["outcome"], "PASS")
        self.assertIn("disagree", result["reason"])
        self.assertIsNone(evidence["review"])
        self.assertIsNone(evidence["decision"])
