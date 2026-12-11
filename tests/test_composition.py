"""Exercise the public stdio boundary, fresh processes and SQLite recovery."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from anti_tsv.demo import perform, tool_call


class CompositionTests(unittest.TestCase):
    def test_repair_to_lesson_to_independent_locked_score(self):
        with TemporaryDirectory() as temp:
            db = Path(temp) / "dossier.sqlite"
            report = perform(db, "repair")
            self.assertEqual(report["fresh_session_revision"], 9)
            study = {"study_id": "recovery-study"}

            def call(role, method, **args):
                return tool_call(db, role, method, {**study, **args})

            call("rehearsal", "open_rehearsal", source_case_id="repair",
                 lesson="Compare the order and payload for each configuration update.",
                 assessor="Integration fixture: every incident is held in both arms.")
            with self.assertRaises(RuntimeError):
                call("rehearsal", "score_rehearsal")
            for arm in ("baseline", "lesson"):
                role = f"rehearsal-{arm}"
                packet = call(role, "read_trial", condition=arm)
                self.assertEqual("prior_lesson" in packet, arm == "lesson")
                for incident in packet["incidents"]:
                    call(role, "submit_judgment", incident_id=incident["incident_id"],
                         condition=arm, decision="hold", reason="Fixed decision for transport regression.")
            score = call("rehearsal", "score_rehearsal")
            self.assertEqual(score["correct_delta_lesson_minus_baseline"], 0)
            self.assertEqual(score["per_condition"]["lesson"], {"correct": 3, "false_accepts": 0, "false_holds": 2})
            self.assertEqual(call("rehearsal", "read_rehearsal")["stage"], "SCORED")
