"""Read the journal and raw receipts after the local transfer faults and recovery."""

from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from employer_lab.evidence import CASE, STUDY, run
from employer_lab.runner import Lab


class TransferLabTests(TestCase):
    def test_corrupt_transfers_cannot_certify_the_partial_repair_or_seed_a_study(self):
        with TemporaryDirectory() as temp:
            lab = Lab(temp)
            run(lab)
            directory = lab.directory / CASE
            receipts = json.loads((directory / "receipts.json").read_text(encoding="utf-8"))
            full = receipts["original_cli"]
            candidate = sha256((directory / "fake_config.py").read_bytes()).hexdigest()
            self.assertEqual(candidate, full["candidate_sha256"])
            self.assertEqual(full, receipts["rerun_cli"])

            transfers = receipts["transfers"]
            green = transfers["green-only"]["transferred_body"]
            self.assertEqual(green["outcome"], "PASS")
            self.assertTrue(all(row["passed"] for row in green["checks"] + green["traces"]))
            self.assertEqual(len(full["checks"]) - len(green["checks"]), 4)
            self.assertEqual(len(full["traces"]) - len(green["traces"]), 3)
            copied = transfers["duplicate"]["transferred_body"]["traces"]
            self.assertEqual(len(copied), len(full["traces"]))
            self.assertEqual(len({row["case"] for row in copied}), len(copied) - 1)
            old = transfers["obsolete-suite"]["transferred_body"]
            self.assertEqual(old["candidate_sha256"], candidate)
            self.assertEqual(old["checks"], full["checks"])
            self.assertNotEqual(old["verifier_sha256"], full["verifier_sha256"])

            with closing(sqlite3.connect(lab.db)) as db:
                events = [json.loads(row[0]) for row in db.execute(
                    "SELECT snapshot FROM config_parity_events WHERE case_id=? ORDER BY revision", (CASE,))]
                studies = db.execute("SELECT count(*) FROM rehearsal_studies WHERE study_id=?", (STUDY,)).fetchone()[0]
                scores = db.execute("SELECT count(*) FROM rehearsal_scores WHERE study_id=?", (STUDY,)).fetchone()[0]
            self.assertEqual((studies, scores), (0, 0))
            self.assertEqual([row["status"] for row in events], ["OPEN", "SUBMITTED", "UNRESOLVED", "UNRESOLVED",
                                                                "UNRESOLVED", "FAILED", "REVIEWED", "RETURNED"])
            submitted = events[1]
            for row in events[2:]:
                self.assertEqual(row["verification"]["candidate_revision"], submitted["revision"])
                self.assertEqual(row["verification"]["candidate_sha256"], candidate)
            self.assertEqual([row["verification"]["reason"] for row in events[2:5]], [
                "The runner did not return all seven acceptance checks.",
                "The runner did not return all six trace comparisons.",
                "The stored TestOps receipt belongs to different bytes or a different suite.",
            ])
            restored = events[5]["verification"]
            self.assertEqual(restored["origin"], "local-testops-runner")
            self.assertEqual({key: restored[key] for key in full}, full)
