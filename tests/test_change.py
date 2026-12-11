"""Revisioned employee handoffs through the public workflow dispatcher."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from anti_tsv.change import REQUIREMENT, dispatch
from anti_tsv.verifier import FIXTURE


class ChangeTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "review.sqlite"
        self.opened = self.call("liaison", "open_change", operation_id="open", requirement=REQUIREMENT)
        self.seed = self.opened["examples"]["seed"]
        self.repair = self.opened["examples"]["repair"]

    def call(self, actor, tool, **args):
        return dispatch(self.db, actor, tool, {"case_id": "config-fake", **args})

    def submit(self, op, rev, candidate):
        return self.call("developer", "submit_candidate", operation_id=op,
                         expected_revision=rev, candidate_sha256=candidate)

    def verify(self, op, rev):
        return self.call("testops", "verify_candidate", operation_id=op, expected_revision=rev)

    def review(self, op, rev, recommendation):
        return self.call("reviewer", "review_candidate", operation_id=op, expected_revision=rev,
                         recommendation=recommendation, rationale="Compared all seven checks and six full traces.")

    def decide(self, op, rev, decision):
        return self.call("owner", "record_disposition", operation_id=op, expected_revision=rev, decision=decision)

    def test_failed_fake_returns_to_coder_and_corrected_bytes_get_a_fresh_review(self):
        self.submit("seed", 1, self.seed)
        failed = self.verify("qa-seed", 2)
        self.assertEqual(failed["status"], "FAILED")
        self.assertEqual(sum(row["passed"] for row in failed["verification"]["checks"]), 1)
        self.assertEqual(sum(row["passed"] for row in failed["verification"]["traces"]), 1)
        order = next(row for row in failed["verification"]["traces"] if row["case"] == "accepted-two")
        event = order["differences"]["first_event"]
        self.assertEqual((event["expected"]["phase"], event["observed"]["phase"]), ("validate", "commit"))
        with self.assertRaises(ValueError):
            self.review("endorse-seed", 3, "accept")
        self.review("review-seed", 3, "return")
        with self.assertRaises(ValueError):
            self.decide("accept-seed", 4, "accept")
        self.decide("return", 4, "return")
        corrected = self.submit("repair", 5, self.repair)
        self.assertIsNone(corrected["verification"])
        self.assertIsNone(corrected["review"])
        with self.assertRaises(ValueError):
            self.decide("skip", 6, "accept")
        verified = self.verify("qa-repair", 6)
        receipt = verified["verification"]
        self.assertEqual(len(receipt["checks"]), 7)
        self.assertEqual(len(receipt["traces"]), 6)
        self.assertTrue(all(row["passed"] for row in receipt["checks"] + receipt["traces"]))
        self.assertEqual(receipt["candidate_revision"], 6)
        self.assertEqual(receipt["candidate_sha256"], self.repair)
        self.assertEqual(receipt["requirement_sha256"], self.opened["requirement_sha256"])
        self.assertEqual(receipt["verifier_sha256"], self.opened["verifier_sha256"])
        self.review("review-repair", 7, "accept")
        accepted = self.decide("accept", 8, "accept")
        self.assertEqual(accepted, self.call("developer", "read_change"))
        self.assertEqual([entry["next_owner"] for entry in accepted["history"]], [
            "developer", "testops", "reviewer", "owner", "developer", "testops", "reviewer", "owner", None,
        ])
        self.assertEqual(accepted["history"][2]["verification"]["outcome"], failed["verification"]["outcome"])
        self.assertEqual(self.call("reviewer", "read_revision", revision=3), failed)
        self.assertEqual(accepted["status"], "ACCEPTED")

    def test_idempotency_conflict_stale_revision_and_forbidden_call_have_no_side_effect(self):
        submitted = self.submit("candidate", 1, self.repair)
        self.verify("qa", 2)
        self.assertEqual(self.submit("candidate", 1, self.repair), submitted)
        self.assertEqual(self.opened, self.call("liaison", "open_change", operation_id="open", requirement=REQUIREMENT))
        with self.assertRaises(ValueError):
            self.submit("candidate", 1, self.seed)
        with self.assertRaises(ValueError):
            self.review("qa", 3, "accept")
        with self.assertRaises(ValueError):
            self.review("stale", 2, "accept")
        with self.assertRaises(ValueError):
            self.call("developer", "verify_candidate", operation_id="self-review", expected_revision=3)
        with self.assertRaises(ValueError):
            self.call("reviewer", "review_candidate", operation_id="blank", expected_revision=3,
                      recommendation="return", rationale="  ")
        with self.assertRaises(ValueError):
            self.decide("bypass", 3, "accept")
        self.assertEqual(self.call("owner", "read_change")["revision"], 3)

    def test_missing_evidence_and_explicit_testops_cli_for_real_custom_candidate(self):
        custom = self.db.parent / "fake_config.py"
        source = (FIXTURE / "repair.py").read_bytes() + b"\n# independent candidate\n"
        custom.write_bytes(source)
        digest = sha256(source).hexdigest()
        self.submit("custom", 1, digest)
        missing = self.verify("missing", 2)
        self.assertEqual(missing["status"], "UNRESOLVED")
        self.assertEqual(missing["next_owner"], "testops")
        with self.assertRaises(ValueError):
            self.review("premature", 3, "accept")
        run = subprocess.run([sys.executable, "-m", "anti_tsv.verifier", "--db", str(self.db),
                              "--candidate", str(custom)], capture_output=True, text=True, check=True, timeout=40)
        self.assertEqual(json.loads(run.stdout)["candidate_sha256"], digest)
        retry = self.verify("received", 3)
        self.assertEqual(retry["verification"]["origin"], "local-testops-runner")
        self.assertEqual(retry["verification"]["candidate_revision"], 2)
        self.assertEqual(retry["status"], "VERIFIED")
        self.assertEqual(self.verify("missing", 2), missing)
        self.review("endorse", 4, "accept")
        self.assertEqual(self.decide("accept", 5, "accept")["status"], "ACCEPTED")

    def test_owner_can_return_a_passing_repair_when_reviewer_declines_it(self):
        self.submit("submit", 1, self.repair)
        self.verify("verify", 2)
        self.review("review", 3, "return")
        with self.assertRaises(ValueError):
            self.decide("accept", 4, "accept")
        self.assertEqual(self.decide("return", 4, "return")["next_owner"], "developer")

    def test_schema_rejects_extra_authority_supplied_results_and_invalid_types(self):
        for role, tool, args in [
            ("owner", "read_change", {"role": "liaison"}),
            ("unknown", "read_change", {}),
            ("developer", "submit_candidate", {"expected_revision": True, "operation_id": "rev", "candidate_sha256": self.repair}),
            ("developer", "submit_candidate", {"expected_revision": 1, "operation_id": "sha", "candidate_sha256": "../fake_config.py"}),
            ("testops", "verify_candidate", {"expected_revision": 1, "operation_id": "forge", "passed": True}),
        ]:
            with self.subTest(tool=tool, args=args), self.assertRaises(ValueError):
                self.call(role, tool, **args)
        self.assertEqual(self.opened, self.call("reviewer", "read_change"))

    def test_concurrent_candidate_submissions_advance_exactly_once(self):
        def submit(op):
            try:
                return self.submit(op, 1, self.seed)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(submit, ["candidate-a", "candidate-b"]))
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertEqual(self.call("testops", "read_change")["revision"], 2)

    def test_verifier_interruption_rolls_back_and_concurrent_retry_shares_one_receipt(self):
        submitted = self.submit("submit", 1, self.repair)
        with patch("anti_tsv.change.verify", side_effect=RuntimeError("interrupted")), self.assertRaises(RuntimeError):
            self.verify("verify", 2)
        self.assertEqual(self.call("owner", "read_change"), submitted)
        with ThreadPoolExecutor(max_workers=2) as workers:
            outcomes = list(workers.map(lambda _: self.verify("verify", 2), range(2)))
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[0]["revision"], 3)

    def test_long_rework_history_is_bounded_and_every_receipt_can_be_recovered(self):
        current = self.submit("submit", 1, "f" * 64)
        first = self.verify("missing", current["revision"])
        current = first
        for index in range(20):
            current = self.verify(f"lookup-{index}", current["revision"])
        self.assertEqual(current["history_total"], 23)
        self.assertEqual(len(current["history"]), 16)
        self.assertEqual(current["history_start_revision"], 8)
        self.assertEqual(self.call("owner", "read_revision", revision=3), first)
        self.assertEqual(self.call("owner", "read_revision", revision=23), current)
        with self.assertRaises(ValueError):
            self.call("owner", "read_revision", revision=24)

    def test_incomplete_stored_receipt_remains_unresolved(self):
        custom = "f" * 64
        self.submit("submit", 1, custom)
        self.verify("missing", 2)
        suite = self.opened["verifier_sha256"]
        incomplete = {"candidate_sha256": custom, "verifier_sha256": suite, "checks": [], "traces": [], "passed": True}
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("INSERT INTO config_parity_receipts VALUES (?,?,?)", (custom, suite, json.dumps(incomplete)))
        result = self.verify("partial", 3)
        self.assertEqual(result["status"], "UNRESOLVED")
        self.assertFalse(result["verification"]["passed"])
        self.assertIn("seven acceptance checks", result["verification"]["reason"])
        with closing(sqlite3.connect(self.db)) as db, db:
            incomplete["candidate_sha256"] = self.seed
            db.execute("UPDATE config_parity_receipts SET receipt=?", (json.dumps(incomplete),))
        self.assertIn("different bytes", self.verify("mismatch", 4)["verification"]["reason"])
        self.review("cannot-recover", 5, "return")
        self.assertEqual(self.decide("reopen", 6, "return")["next_owner"], "developer")
