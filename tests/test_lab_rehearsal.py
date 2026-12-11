from copy import deepcopy
import unittest

from anti_tsv.rehearsal_cases import incidents
from employer_lab.review_rules import review_global_barrier, review_per_change, review_reported_outcomes


class LabReviewRulesTests(unittest.TestCase):
    def setUp(self):
        self.packets = {packet["incident_id"]: packet for packet in incidents()}

    def test_status_checks_miss_three_different_defects_without_incident_ids(self):
        for key, reason in [("h17", "audit had yet to validate"), ("h46", "D-1 during commit"),
                            ("h85", "index still needed rollback")]:
            with self.subTest(key=key):
                packet = deepcopy(self.packets[key])
                del packet["incident_id"]
                self.assertEqual(review_reported_outcomes(packet)[0], "accept")
                decision, diagnosis = review_per_change(packet)
                self.assertEqual(decision, "hold")
                self.assertIn(reason, diagnosis)

    def test_global_barrier_wrongly_couples_independent_changes(self):
        overlap = self.packets["h28"]
        self.assertEqual(review_global_barrier(overlap)[0], "hold")
        self.assertEqual(review_per_change(overlap)[0], "accept")
        serial = deepcopy(overlap)
        serial["events"].sort(key=lambda event: event["change"])
        # Serializing B then C still puts B's commit before C's first validation.
        self.assertEqual(review_global_barrier(serial)[0], "hold")
        self.assertEqual(review_per_change(serial)[0], "accept")
        self.assertEqual(review_global_barrier(self.packets["h63"])[0], "accept")

    def test_compensating_the_last_observer_repairs_the_rejected_update(self):
        packet = self.packets["h85"]
        last = packet["events"][-1]
        packet["events"].append({**last, "observer": "index"})
        self.assertEqual(review_per_change(packet)[0], "accept")
        packet["events"][-1]["version"] = "F-2"
        self.assertIn("expected F-1", review_per_change(packet)[1])

    def test_validator_must_see_the_proposed_version_in_registration_order(self):
        packet = self.packets["h63"]
        packet["events"][0], packet["events"][1] = packet["events"][1], packet["events"][0]
        self.assertIn("Unexpected validation", review_per_change(packet)[1])
        packet["events"][0]["version"] = "unknown"
        self.assertIn("expected E-2", review_per_change(packet)[1])

    def test_release_requires_all_commits_and_the_reported_outcome(self):
        packet = self.packets["h63"]
        missing = packet["events"].pop()
        self.assertIn("Incomplete callbacks", review_per_change(packet)[1])
        packet["events"].append(missing)
        packet["outcomes"]["E"] = "rejected"
        self.assertEqual(review_per_change(packet)[0], "hold")
