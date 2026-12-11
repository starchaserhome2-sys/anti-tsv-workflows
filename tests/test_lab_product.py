import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from employer_lab.product.exercise import INCIDENTS, compare, run_incident, smoke_passes
from employer_lab.qualification import PARTIAL, qualify_local_copy
from employer_lab.runner import Lab


class CatalogueRolloutTests(unittest.TestCase):
    def test_green_search_smoke_hides_a_write_before_the_second_vote(self):
        seed = run_incident("seed", "clean")
        reference = run_incident("reference", "clean")
        self.assertTrue(smoke_passes(seed))
        self.assertEqual(seed["state"], reference["state"])
        first = compare(reference, seed)["first_event_difference"]
        self.assertEqual(first["position"], 2)
        self.assertEqual((first["observed"]["phase"], first["observed"]["actor"]), ("commit", "search-router"))
        self.assertEqual((first["expected"]["phase"], first["expected"]["actor"]), ("validate", "catalogue-writer"))

    def test_veto_loses_a_real_write_from_search(self):
        seed = run_incident("seed", "veto")
        self.assertIsNone(seed["exception"])
        self.assertEqual(seed["state"]["published_release"], "winter")
        self.assertEqual((seed["state"]["reader_index"], seed["state"]["writer_index"]), ("green", "blue"))
        self.assertFalse(seed["state"]["new_sku_searchable"])
        repaired = run_incident("repair", "veto")
        self.assertEqual(repaired["exception"], "RedactionConfigurationException")
        self.assertEqual(repaired["state"]["published_release"], "spring")
        self.assertTrue(repaired["state"]["new_sku_searchable"])

    def test_local_partial_fix_has_expected_problems_after_veto_is_fixed(self):
        for incident in INCIDENTS:
            with self.subTest(incident=incident):
                reference = run_incident("reference", incident)
                partial = run_incident("order-only", incident)
                self.assertEqual(partial, run_incident(PARTIAL, incident))
                self.assertEqual(compare(reference, partial)["matches"], incident in ("clean", "veto", "typed-error"))
                self.assertEqual(reference, run_incident("repair", incident))
        self.assertEqual(run_incident("order-only", "payload")["state"]["lamp_results"], ["desk-lamp", "studio-lamp"])
        self.assertEqual(run_incident("repair", "payload")["state"]["lamp_results"], ["studio-lamp", "desk-lamp"])

    def test_compensation_failure_preserves_evidence_of_split_state_and_retry(self):
        observed = run_incident("repair", "rollback-fault")
        self.assertEqual([e["actor"] for e in observed["events"] if e["phase"] == "rollback"],
                         ["search-router", "catalogue-writer"])
        self.assertEqual(observed["cause"], "OSError")
        self.assertEqual(observed["state"]["reader_index"], "green")
        self.assertEqual(observed["state"]["writer_index"], "blue")
        self.assertFalse(observed["state"]["new_sku_searchable"])
        self.assertTrue(observed["after_retry"]["state"]["new_sku_searchable"])
        self.assertEqual(observed["after_retry"]["state"]["published_release"], "winter")

    def test_red_and_green_contract_commands_have_distinct_exit_codes(self):
        root = Path(__file__).resolve().parents[1]
        for implementation, code in (("seed", 1), ("repair", 0)):
            result = subprocess.run([sys.executable, "-m", "employer_lab.product", "--implementation",
                                     implementation, "--incident", "veto", "--check", "contract"],
                                    cwd=root, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["check"]["passed"], code == 0)

    def test_custom_candidate_receipt_and_edit_preservation(self):
        with TemporaryDirectory() as tmp:
            lab = Lab(tmp)
            receipt = qualify_local_copy(lab, "order-only")
            self.assertEqual(receipt["outcome"], "FAIL")
            self.assertEqual(sum(row["passed"] for row in receipt["checks"]), 3)
            candidate = lab.directory / "developer" / "fake_config.py"
            self.assertEqual(candidate.read_bytes(), PARTIAL.read_bytes())
            edited = candidate.read_bytes() + b"\n# local repair\n"
            candidate.write_bytes(edited)
            with self.assertRaises(FileExistsError):
                qualify_local_copy(lab, "order-only")
            self.assertEqual(candidate.read_bytes(), edited)

    def test_alias_matches_reference_but_fails_the_independence_check(self):
        for incident in INCIDENTS:
            self.assertEqual(run_incident("oracle-alias", incident), run_incident("reference", incident))
        with TemporaryDirectory() as tmp:
            receipt = qualify_local_copy(Lab(tmp), "oracle-alias")
        self.assertTrue(all(row["passed"] for row in receipt["traces"]))
        self.assertEqual([row["name"] for row in receipt["checks"] if not row["passed"]],
                         ["test_fake_has_no_direct_reference_import"])
