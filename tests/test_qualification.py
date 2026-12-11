"""Receipt completeness, candidate identity and reproducibility of the pilot fixture."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase

from anti_tsv.verifier import CHECKS, FIXTURE, SCENARIOS, _interpret, builtin_candidates


class QualificationTests(TestCase):
    def setUp(self):
        self.digest = "1" * 64
        self.report = {
            "checks": [{"name": name, "passed": True} for name in sorted(CHECKS)],
            "traces": [{"case": case, "passed": True} for case in sorted(SCENARIOS)],
        }

    def test_duplicate_method_cannot_replace_a_missing_one(self):
        self.report["checks"][-1] = self.report["checks"][0]
        self.assertEqual(_interpret(self.digest, self.report)["outcome"], "UNRESOLVED")

    def test_missing_trace_and_non_boolean_observation_remain_unresolved(self):
        original = self.report["traces"].pop()
        self.assertEqual(_interpret(self.digest, self.report)["outcome"], "UNRESOLVED")
        self.report["traces"].append({**original, "passed": 1})
        self.assertEqual(_interpret(self.digest, self.report)["outcome"], "UNRESOLVED")

    def test_single_behavior_difference_vetoes_otherwise_passing_candidate(self):
        self.report["traces"][0]["passed"] = False
        self.report["passed"] = True
        result = _interpret(self.digest, self.report)
        self.assertFalse(result["passed"])
        self.assertEqual(result["outcome"], "FAIL")

    def test_source_identity_is_exact_bytes(self):
        expected = {key: sha256((FIXTURE / name).read_bytes()).hexdigest()
                    for key, name in (("seed", "fake_config.py"), ("repair", "repair.py"))}
        self.assertEqual(builtin_candidates(), expected)
        self.assertNotEqual(expected["seed"], expected["repair"])

    def test_reference_and_buggy_fake_regenerate_original_six_recorded_traces(self):
        original = Path(__file__).resolve().parents[1] / "cases/change-review/observations.json"
        run = subprocess.run([sys.executable, "-I", "-B", "capture_contract_traces.py"], cwd=FIXTURE,
                             capture_output=True, text=True, check=True, timeout=20)
        self.assertEqual(json.loads(run.stdout), json.loads(original.read_text(encoding="utf-8")))
