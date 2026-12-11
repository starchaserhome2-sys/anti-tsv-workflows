"""Independent observations on the editable desk and public MCP evidence."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from employer_lab.handoffs import run
from employer_lab.legacy_desk import LegacyDesk
from employer_lab.runner import Lab


class HandoffLabTests(TestCase):
    def test_returned_ticket_accepts_different_bytes_under_the_old_checks(self):
        with TemporaryDirectory() as temp:
            desk = LegacyDesk(Path(temp) / "ticket.json")
            desk.open()
            desk.submit(desk.read(), "version-one")
            desk.mark_checks(["PASS"])
            desk.recommend("return", "Repeat the consumer rollout.")
            desk.submit(desk.read(), "version-two")
            self.assertTrue(desk.sign_off("developer"))
            form = desk.read()
            self.assertEqual((form["status"], form["candidate"], form["signed_by"]),
                             ("accepted", "version-two", "developer"))
            self.assertEqual(form["checks"], ["PASS"])
            self.assertEqual(form["review"]["decision"], "return")

    def test_lab_reports_only_committed_effects_and_recovers_the_original_receipt(self):
        with TemporaryDirectory() as temp:
            lab = Lab(Path(temp))
            run(lab)
            with closing(sqlite3.connect(lab.db)) as db:
                history = db.execute("SELECT revision, action, snapshot FROM config_parity_events "
                                     "WHERE case_id='desk-shift' ORDER BY revision").fetchall()
                race = db.execute("SELECT actor, snapshot FROM config_parity_events "
                                  "WHERE case_id='desk-concurrent' AND revision=2").fetchall()
            self.assertEqual([rev for rev, _, _ in history], list(range(1, 20)))
            self.assertEqual(json.loads(history[-1][2])["status"], "ACCEPTED")
            self.assertEqual(len(race), 1)
            self.assertEqual(race[0][0], "developer")
            observations = [row["evidence"] for row in lab.results]
            original = next(row for row in observations if "recovered_verdict" in row)
            self.assertLess(original["lookup_revision"], original["visible_from_revision"])
            old = json.loads(history[original["lookup_revision"] - 1][2])
            self.assertEqual(original["recovered_reason"], old["verification"]["reason"])
            receipts = [json.loads(snapshot)["verification"] for _, action, snapshot in history
                        if action == "verify_candidate"]
            self.assertEqual([r["outcome"] for r in receipts], ["UNRESOLVED"] * 6 + ["PASS", "FAIL", "PASS"])
            self.assertEqual(receipts[-3]["origin"], "local-testops-runner")
            self.assertEqual(len({r["candidate_sha256"] for r in receipts[-3:]}), 3)
            self.assertEqual(sum("persisted_candidate_sha256" in item for item in observations), 1)
            reported_winner = next(item["persisted_candidate_sha256"] for item in observations
                                   if "persisted_candidate_sha256" in item)
            self.assertEqual(reported_winner, json.loads(race[0][1])["candidate_sha256"])
