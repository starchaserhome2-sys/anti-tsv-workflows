"""A local application's qualification and study share one profile-bound journal."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from anti_tsv.server import StdioPeer


class CoverageProfile:
    requirement = "test-coverage-v1"
    criteria = {"scope": "Verify one coverage result"}

    def builtin_candidates(self):
        return {"candidate": "a" * 64}

    def suite_identity(self):
        return "b" * 64

    def verify(self, db, candidate):
        return {"candidate_sha256": candidate, "verifier_sha256": self.suite_identity(),
                "passed": True, "outcome": "PASS"}

    def rehearsal_suite(self):
        return {"instructions": "Decide if coverage is established.", "rubric": "coverage-v1",
                "packets": [{"incident_id": "one", "observation": "incomplete"}],
                "answers": {"one": {"expected_decision": "hold", "evidence": "missing period"}}}


class WorkflowProfileTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "shared.sqlite"
        self.profile = CoverageProfile()
        self.action("liaison", "open_change", operation_id="open", requirement=self.profile.requirement)
        self.action("developer", "submit_candidate", expected_revision=1,
                    operation_id="submit", candidate_sha256="a" * 64)

    def call(self, role, name, kwargs, profile):
        return StdioPeer(self.db, role, profile=profile).call({"name": name, "arguments": kwargs})

    def action(self, role, name, **kwargs):
        key = "study_id" if role.startswith("rehearsal") else "case_id"
        result = self.call(role, name, {key: "example", **kwargs}, self.profile)
        self.assertFalse(result["isError"], result["structuredContent"])
        return result["structuredContent"]

    def test_frozen_external_study_and_profile_isolation(self):
        self.action("testops", "verify_candidate", expected_revision=2, operation_id="run")
        self.action("reviewer", "review_candidate", expected_revision=3, operation_id="review",
                    recommendation="accept", rationale="Coverage check passed.")
        self.action("owner", "record_disposition", expected_revision=4, operation_id="accept", decision="accept")
        self.action("rehearsal", "open_rehearsal", source_case_id="example", lesson="Inspect missing periods.",
                    assessor="test")
        for other in (None, CoverageProfile()):
            if other is not None:
                other.criteria = {"scope": "A different specification under the same ID"}
            for role, tool, args in [
                ("owner", "read_change", {"case_id": "example"}),
                ("owner", "read_revision", {"case_id": "example", "revision": 1}),
                ("rehearsal-lesson", "read_trial", {"study_id": "example", "condition": "lesson"}),
                ("rehearsal", "read_rehearsal", {"study_id": "example"}),
            ]:
                with self.subTest(role=role, tool=tool, profile=other):
                    self.assertTrue(self.call(role, tool, args, other)["isError"])
        with patch.object(self.profile, "rehearsal_suite", side_effect=AssertionError("must use frozen study")):
            for arm in ("baseline", "lesson"):
                role = "rehearsal-" + arm
                trial = self.action(role, "read_trial", condition=arm)
                self.assertEqual(trial["incidents"], [{"incident_id": "one", "observation": "incomplete"}])
                self.assertNotIn("answers", trial)
                self.assertEqual("prior_lesson" in trial, arm == "lesson")
                self.action(role, "submit_judgment", condition=arm, incident_id="one", decision="hold",
                            reason="Missing period.")
            score = self.action("rehearsal", "score_rehearsal")
            self.assertEqual(score["source"]["requirement"], self.profile.requirement)
            self.assertEqual(score["paired_incidents"][0]["expected_decision"], "hold")
            self.assertEqual(score["per_condition"]["lesson"]["correct"], 1)

    def test_receipt_mismatch_leaves_submitted_candidate_intact(self):
        with patch.object(self.profile, "verify", return_value={
            "outcome": "PASS", "passed": True, "candidate_sha256": "c" * 64, "verifier_sha256": "b" * 64
        }):
            result = self.call("testops", "verify_candidate", {
                "case_id": "example", "expected_revision": 2, "operation_id": "mismatch"
            }, self.profile)
            self.assertTrue(result["isError"])
            self.assertEqual(self.action("developer", "read_change")["status"], "SUBMITTED")
