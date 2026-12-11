"""Commission and qualify the four candidates exercised by the catalogue application."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from anti_tsv.verifier import FIXTURE
from .product.exercise import ADAPTERS, INCIDENTS, compare, run_incident, smoke_passes


CASE = "rollout-repair"
PARTIAL = Path(__file__).parent / "product" / "order_only.py"
ALIAS = Path(__file__).parent / "product" / "oracle_alias.py"
SOURCES = {"seed": FIXTURE / "fake_config.py", "order-only": PARTIAL, "oracle-alias": ALIAS,
           "repair": FIXTURE / "repair.py"}


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def demonstrate_storefront(lab):
    observations = {name: {incident: run_incident(name, incident) for incident in INCIDENTS}
                    for name in ADAPTERS}
    save(lab.directory / "catalogue-observations.json", observations)
    reference = observations["reference"]
    for incident in INCIDENTS:
        if not compare(reference[incident], observations["repair"][incident])["matches"]:
            raise RuntimeError(f"The example repair diverged from the reference on {incident}")
    if not smoke_passes(observations["seed"]["clean"]):
        raise RuntimeError("The intentionally weak smoke test should pass on the seed")

    stories = [
        ("clean", "A green search smoke test hides early writes",
         "The winter catalogue is published and search finds studio-lamp. The ordinary smoke test passes.",
         "Compare callbacks. At event 2 the seed commits the router while the reference validates the writer."),
        ("veto", "A rejected catalogue splits readers and writers",
         "The seed reports success. The router searches green, the writer writes blue, and its new SKU disappears from search.",
         "The repaired adapter stops after the writer vetoes. Both components still use blue and the new SKU is searchable."),
        ("validation-error", "The caller loses the validation failure contract",
         "The seed exposes LookupError after moving the search router to green.",
         "The repair raises RedactionConfigurationException with LookupError as its cause. Nothing has committed."),
        ("typed-error", "A typed failure alone hides partial state",
         "Both adapters propagate the typed engine exception. The seed has already switched the reader.",
         "Inspect the event sequence and indices. A typed failure leaves both repaired components on blue."),
        ("payload", "A price-sort preview changes the live ranking",
         "The router's validation preview leaks into the writer's input and the published configuration. Desk lamp ranks first.",
         "Isolate callback payloads. Studio lamp stays first under the requested relevance ranking."),
        ("commit-fault", "A late write leaves observers on an unpublished release",
         "The storefront write fails. The registry still says spring but the seed's router and writer use green.",
         "Seven acceptance methods include compensation. The repair restores both earlier subscribers to blue."),
        ("rollback-fault", "One failed rollback must leave the next subscriber a recovery path",
         "The seed skips compensation. Its reader and writer both stay on green after the storefront fails.",
         "The router's rollback also fails. The repair still restores the writer to blue. Once faults clear, a retry reunites them on green."),
    ]
    for incident, problem, baseline, workflow in stories:
        observed = observations["seed"][incident]
        correction = observations["repair"][incident]
        difference = compare(reference[incident], observed)
        if difference["matches"]:
            raise RuntimeError(f"Missing seeded failure on {incident}")
        evidence = {"incident": incident, "seed": observed["state"], "repair": correction["state"],
                    "seed_exception": observed["exception"], "repair_exception": correction["exception"],
                    "repair_exception_cause": correction["cause"],
                    "first_event_difference": difference["first_event_difference"]}
        if incident == "rollback-fault":
            evidence["repair_rollback_sequence"] = [e["actor"] for e in correction["events"] if e["phase"] == "rollback"]
            evidence["recovered_after_retry"] = correction["after_retry"]["state"]
        lab.record(problem, baseline, workflow, evidence)
    return observations


def qualify_local_copy(lab, name):
    # This is trusted local Python supplied by this example, submitted under the
    # same single-file edit scope an employer can use for their own repair.
    workspace = lab.directory / "developer"
    if name == "oracle-alias":
        workspace = workspace / "oracle-alias"
    workspace.mkdir(parents=True, exist_ok=True)
    candidate = workspace / "fake_config.py"
    source = SOURCES[name].read_bytes()
    if candidate.exists() and candidate.read_bytes() != source:
        raise FileExistsError("The local candidate has been edited. Run this demonstration in a new directory.")
    candidate.write_bytes(source)
    run = subprocess.run([sys.executable, "-B", "-m", "anti_tsv.verifier", "--db", str(lab.db),
                          "--candidate", str(candidate)], capture_output=True, text=True, timeout=35,
                         cwd=Path(__file__).resolve().parents[1])
    if run.returncode != 1:
        raise RuntimeError(f"Expected a rejected local candidate, verifier exit {run.returncode}: {run.stderr}")
    receipt = json.loads(run.stdout)
    if receipt["outcome"] != "FAIL" or receipt["candidate_sha256"] != sha256(candidate.read_bytes()).hexdigest():
        raise RuntimeError("The local verifier did not qualify the bytes of the partial repair")
    return receipt


def run(lab):
    observations = demonstrate_storefront(lab)
    dossier = lab.call("liaison", "open_change", case_id=CASE, operation_id="commission",
                       requirement="config-observer-parity-v1")
    receipts = {}
    for name, source in SOURCES.items():
        digest = sha256(source.read_bytes()).hexdigest()
        submitted = lab.call("developer", "submit_candidate", case_id=CASE, operation_id=f"submit-{name}",
                             expected_revision=dossier["revision"], candidate_sha256=digest)
        verified = lab.call("testops", "verify_candidate", case_id=CASE, operation_id=f"verify-{name}",
                            expected_revision=submitted["revision"])
        if name in ("order-only", "oracle-alias"):
            if verified["status"] != "UNRESOLVED":
                raise RuntimeError("An unregistered custom candidate acquired a verdict")
            unresolved = verified["verification"]
            local = qualify_local_copy(lab, name)
            verified = lab.call("testops", "verify_candidate", case_id=CASE, operation_id=f"verify-local-{name}",
                                expected_revision=verified["revision"])
            stored = verified["verification"]
            if (stored["origin"] != "local-testops-runner" or stored["checks"] != local["checks"]
                    or stored["traces"] != local["traces"]):
                raise RuntimeError("TestOps did not recover the local runner's complete receipt")
            if name == "order-only":
                lab.record("A candidate digest arrives without independent evidence",
                           "A developer can identify the proposed patch before TestOps has run it.",
                           "Verification first returns UNRESOLVED. TestOps runs the trusted copy locally and verifies the same digest again.",
                           {"candidate_sha256": digest, "initial_verdict": unresolved["outcome"],
                            "reason": unresolved["reason"], "after_local_run": stored["outcome"],
                            "origin": stored["origin"], "candidate_file": "developer/fake_config.py"})
        receipt = verified["verification"]
        counts = (sum(row["passed"] for row in receipt["checks"]), sum(row["passed"] for row in receipt["traces"]))
        expected = {"seed": (1, 1), "order-only": (3, 3), "oracle-alias": (6, 6), "repair": (7, 6)}[name]
        if counts != expected or receipt["candidate_sha256"] != digest:
            raise RuntimeError(f"Unexpected qualification for {name}: {counts}")
        passing = name == "repair"
        decision = "accept" if passing else "return"
        reason = {
            "seed": "Search router committed before catalogue writer voted. Seed fails observer parity.",
            "order-only": "All votes precede writes, but the late storefront failure left both prior subscribers on green.",
            "oracle-alias": "The candidate imports the reference implementation. Both sides of every trace ran the same code.",
            "repair": "All seven methods and six reference traces pass on the submitted repair.",
        }[name]
        reviewed = lab.call("reviewer", "review_candidate", case_id=CASE, operation_id=f"review-{name}",
                            expected_revision=verified["revision"], recommendation=decision, rationale=reason)
        dossier = lab.call("owner", "record_disposition", case_id=CASE, operation_id=f"decide-{name}",
                           expected_revision=reviewed["revision"], decision=decision)
        if dossier["status"] != ("ACCEPTED" if passing else "RETURNED"):
            raise RuntimeError("Unexpected change owner disposition")
        receipts[name] = {"verification_revision": verified["revision"], "receipt": receipt,
                          "disposition": dossier["status"], "disposition_revision": dossier["revision"]}
        if name == "oracle-alias":
            failed = [row["name"] for row in receipt["checks"] if not row["passed"]]
            if (failed != ["test_fake_has_no_direct_reference_import"]
                    or observations["oracle-alias"] != observations["reference"]):
                raise RuntimeError("The circular comparison did not expose the independence failure")
            lab.record("A fake that imports its oracle scores perfect trace agreement",
                       "Every storefront incident and all six verifier traces match because the candidate is an alias for the reference class.",
                       "The direct-reference-import check fails. The reviewer returns the candidate despite its perfect trace score.",
                       {"source": "employer_lab/product/oracle_alias.py", "candidate_sha256": digest,
                        "acceptance_checks_passed": counts[0], "matching_traces": counts[1],
                        "failed_check": failed[0], "owner_decision": dossier["decision"]})
    save(lab.directory / "qualification-receipts.json", receipts)
    difference = compare(observations["reference"]["commit-fault"], observations["order-only"]["commit-fault"])
    lab.record("A plausible fix passes the original symptom and still breaks recovery",
               "The order-only patch passes the catalogue veto case. A later storefront write failure leaves both prior subscribers on green.",
               "TestOps reports 3/7 checks and 3/6 traces on the partial patch. The owner returns it, then accepts the full repair at 7/7 and 6/6.",
               {"case_id": CASE, "owner_revision": dossier["revision"],
                "partial_fix_veto_matches": compare(observations["reference"]["veto"],
                                                    observations["order-only"]["veto"])["matches"],
                "partial_fix_commit_fault": difference, "receipt_file": "qualification-receipts.json"})
    earlier = lab.call("testops", "read_revision", case_id=CASE, revision=receipts["seed"]["verification_revision"])
    if earlier["verification"] != receipts["seed"]["receipt"]:
        raise RuntimeError("The earlier seed receipt could not be recovered after acceptance")
    return dossier
