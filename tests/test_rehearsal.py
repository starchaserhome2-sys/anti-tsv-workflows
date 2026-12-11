from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from anti_tsv.change import REQUIREMENT, dispatch as repair
from anti_tsv.rehearsal import dispatch
from anti_tsv.rehearsal_cases import adjudicate, incidents


EXPECTED = {"h17": "hold", "h28": "accept", "h46": "hold", "h63": "accept", "h85": "hold"}


class RehearsalOracleTests(unittest.TestCase):
    def test_misleading_context_and_three_independent_failures(self):
        packets = incidents()
        judgments = {p["incident_id"]: adjudicate(p) for p in packets}
        self.assertEqual({key: row["expected_decision"] for key, row in judgments.items()}, EXPECTED)
        self.assertEqual(judgments["h17"]["evidence"]["expected_event"]["phase"], "validate")
        self.assertEqual(judgments["h46"]["evidence"]["observed_event"]["version"], "D-1")
        self.assertIsNone(judgments["h85"]["evidence"]["observed_event"])

    def test_reordering_independent_transactions_preserves_verdict(self):
        packet = incidents()[1]
        ordered = deepcopy(packet)
        ordered["events"].sort(key=lambda e: e["change"])
        self.assertEqual(adjudicate(ordered), adjudicate(packet))
        ordered["events"].reverse()
        self.assertEqual(adjudicate(ordered)["expected_decision"], "hold")

    def test_unknown_observer_lifecycle_or_wrong_reported_outcome_is_held(self):
        clean = incidents()[3]
        for change in ("outcome", "event", "missing_end", "additional_outcome"):
            with self.subTest(change=change):
                packet = deepcopy(clean)
                if change == "outcome":
                    packet["outcomes"]["E"] = "rejected"
                elif change == "event":
                    packet["events"][-1]["change"] = "unregistered"
                elif change == "missing_end":
                    packet["events"].pop()
                else:
                    packet["outcomes"]["Z"] = "applied"
                self.assertEqual(adjudicate(packet)["expected_decision"], "hold")

    def test_published_paired_scorecard_replays_from_its_original_packets(self):
        path = Path(__file__).resolve().parents[1] / "research/rehearsal/codex-trial.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        card = record["scorecard"]
        common = record["shared_packet"]
        self.assertEqual(sha256(record["assessor_skill_text"].encode()).hexdigest(), record["skill_sha256"])
        self.assertEqual(len(card["paired_incidents"]), len(common["incidents"]))
        expected = {p["incident_id"]: adjudicate(p) for p in common["incidents"]}
        self.assertCountEqual([r["incident_id"] for r in card["paired_incidents"]], expected.keys())
        for arm in ("baseline", "lesson"):
            packet = {**common, "condition": arm}
            if arm == "lesson":
                packet["prior_lesson"] = card["prior_lesson"]
            encoded = json.dumps(packet, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(sha256(encoded).hexdigest(), record["packet_sha256"][arm])
            correct = false_accepts = false_holds = 0
            for row in card["paired_incidents"]:
                adjudication = expected[row["incident_id"]]
                self.assertEqual(row["evidence"], adjudication["evidence"])
                self.assertEqual(row["expected_decision"], adjudication["expected_decision"])
                decision = row[arm]["decision"]
                matches = decision == adjudication["expected_decision"]
                self.assertEqual(matches, row[arm]["correct"])
                correct += int(matches)
                false_accepts += int(not matches and decision == "accept")
                false_holds += int(not matches and decision == "hold")
            self.assertEqual(card["per_condition"][arm],
                             {"correct": correct, "false_accepts": false_accepts, "false_holds": false_holds})


class RehearsalJournalTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "journal.sqlite"
        self.spec = {"source_case_id": "repair", "lesson": "Compare the full callback trace per change.",
                     "assessor": "scripted reviewer, identical packet prompt, one attempt"}
        self.opened = repair(self.db, "liaison", "open_change",
                             {"case_id": "repair", "operation_id": "open", "requirement": REQUIREMENT})

    def call(self, tool, role="rehearsal", **args):
        return dispatch(self.db, role, tool, {"study_id": "transfer", **args})

    def accept_repair(self):
        revision = self.opened["revision"]
        for role, tool, args in [
            ("developer", "submit_candidate", {"candidate_sha256": self.opened["examples"]["repair"]}),
            ("testops", "verify_candidate", {}),
            ("reviewer", "review_candidate", {"recommendation": "accept", "rationale": "All required checks passed."}),
            ("owner", "record_disposition", {"decision": "accept"}),
        ]:
            dossier = repair(self.db, role, tool, {"case_id": "repair", "operation_id": tool,
                                                   "expected_revision": revision, **args})
            revision = dossier["revision"]
        return dossier

    def test_refuses_open_source_or_unpinned_lesson(self):
        with self.assertRaisesRegex(ValueError, "accepted"):
            self.call("open_rehearsal", **self.spec)
        dossier = self.accept_repair()
        first = self.call("open_rehearsal", **self.spec)
        self.assertEqual(first["source"]["reviewed_receipt_sha256"], dossier["review"]["receipt_sha256"])
        self.assertEqual(self.call("open_rehearsal", **self.spec), first)
        for field in ("assessor", "lesson"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "already exists"):
                self.call("open_rehearsal", **{**self.spec, field: "a different study"})

    def test_isolation_freeze_complete_scoring_and_reopen(self):
        self.accept_repair()
        self.call("open_rehearsal", **self.spec)
        base = self.call("read_trial", "rehearsal-baseline", condition="baseline")
        with_lesson = self.call("read_trial", "rehearsal-lesson", condition="lesson")
        self.assertEqual(base["incidents"], with_lesson["incidents"])
        self.assertNotIn("prior_lesson", base)
        self.assertEqual(with_lesson["prior_lesson"], self.spec["lesson"])
        self.assertNotIn("answers", base)
        for arm in ("baseline", "lesson"):
            role = f"rehearsal-{arm}"
            with self.assertRaisesRegex(ValueError, "other review condition"):
                self.call("read_trial", role, condition="lesson" if arm == "baseline" else "baseline")
            with self.assertRaisesRegex(ValueError, "unavailable"):
                self.call("score_rehearsal", role)
            for incident in base["incidents"]:
                key = incident["incident_id"]
                decision = EXPECTED[key] if arm == "lesson" else "accept"
                args = {"condition": arm, "incident_id": key, "decision": decision, "reason": "Fixture judgment."}
                with self.assertRaisesRegex(ValueError, "withheld"):
                    self.call("score_rehearsal")
                receipt = self.call("submit_judgment", role, **args)
                self.assertEqual(receipt, self.call("submit_judgment", role, **args))
                self.assertNotIn("correct", receipt)
                with self.assertRaisesRegex(ValueError, "frozen"):
                    self.call("submit_judgment", role, **{**args, "reason": "Changed conclusion."})
                self.assertIn(key, self.call("read_trial", role, condition=arm)["submitted"])
        card = self.call("score_rehearsal")
        self.assertEqual(card["per_condition"]["baseline"], {"correct": 2, "false_accepts": 3, "false_holds": 0})
        self.assertEqual(card["correct_delta_lesson_minus_baseline"], 3)
        self.assertEqual(len(card["paired_incidents"]), 5)
        self.assertEqual(card, self.call("score_rehearsal"))
        self.assertEqual(self.call("read_rehearsal")["stage"], "SCORED")

    def test_concurrent_incompatible_judgments_freeze_exactly_one(self):
        self.accept_repair()
        self.call("open_rehearsal", **self.spec)

        def submit(decision):
            try:
                return self.call("submit_judgment", "rehearsal-baseline", incident_id="h17",
                                 condition="baseline", decision=decision, reason="Initial observation.")["frozen"]
            except ValueError as error:
                self.assertIn("frozen", str(error))
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(submit, ("accept", "hold")), [True, False])
        self.assertEqual(self.call("read_rehearsal")["frozen"], {"baseline": 1, "lesson": 0})
