"""Reproduce three faulty receipt transfers inside the employer lab's local journal.

The trusted operator deliberately replaces only the cached CLI receipt for this
candidate. MCP employees have no receipt-import tool. The MCP event journal is
written only by the server, so every recorded refusal and revision is genuine.
"""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from anti_tsv.change import REQUIREMENT
from anti_tsv.verifier import FIXTURE
from .handoffs import refused, require, transition
from .runner import ROOT


CASE = "evidence-transfer"
STUDY = "evidence-transfer-lesson"


def run_verifier(db, candidate, suite_root):
    run = subprocess.run([sys.executable, "-B", "-m", "anti_tsv.verifier", "--db", str(db),
                          "--candidate", str(candidate)], cwd=suite_root, capture_output=True,
                         text=True, encoding="utf-8", timeout=45)
    require(run.returncode == 1, f"Expected the partial repair to fail. Exit {run.returncode}: {run.stderr}")
    receipt = json.loads(run.stdout)
    require(receipt["outcome"] == "FAIL" and receipt["candidate_sha256"] == sha256(candidate.read_bytes()).hexdigest(),
            "The local CLI did not return a failing receipt for this candidate")
    return receipt


def archived_receipt(db, candidate):
    # Model two installations of the verifier. A comment in a pinned file gives
    # the fixture a different suite identity while preserving every check.
    with TemporaryDirectory(prefix="archived-testops-") as temporary:
        archive = Path(temporary)
        package = archive / "anti_tsv"
        fixture = package / "fixtures" / "config_parity"
        copytree(FIXTURE, fixture, ignore=ignore_patterns("__pycache__", "*.pyc"))
        for name in ("__init__.py", "verifier.py"):
            copyfile(ROOT / "anti_tsv" / name, package / name)
        with (fixture / "acceptance.py").open("ab") as source:
            source.write(b"\n# Simulated previous suite installation for the evidence-transfer exercise.\n")
        return run_verifier(db, candidate, archive)


def green_rows(receipt):
    # A dashboard export keeps its active 'passing' filter, then recomputes its headline.
    checks = [row for row in receipt["checks"] if row["passed"]]
    traces = [row for row in receipt["traces"] if row["passed"]]
    all_green = bool(checks and traces) and all(row["passed"] for row in checks + traces)
    return {**receipt, "checks": checks, "traces": traces, "passed": all_green,
            "outcome": "PASS" if all_green else "FAIL"}


def repeated_trace(receipt):
    # A copy/paste fills a missing trace slot with an earlier, passing comparison.
    traces = list(receipt["traces"])
    missing = next(index for index, row in enumerate(traces) if not row["passed"])
    traces[missing] = next(row for row in traces if row["passed"])
    return {**receipt, "traces": traces}


def latest_for_candidate(db_path, digest):
    # A legacy desk takes the most recently inserted receipt, regardless of suite.
    with closing(sqlite3.connect(db_path)) as db:
        row = db.execute("SELECT receipt FROM config_parity_receipts WHERE candidate_sha256=? "
                         "ORDER BY rowid DESC LIMIT 1", (digest,)).fetchone()
    return json.loads(row[0])


def inject_transfer(db_path, current_receipt, transferred):
    # Fault injection by the trusted local lab operator. A naive importer indexes
    # the received body under today's work order, without validating the body.
    with closing(sqlite3.connect(db_path)) as db, db:
        updated = db.execute("UPDATE config_parity_receipts SET receipt=? "
                             "WHERE candidate_sha256=? AND verifier_sha256=?",
                             (json.dumps(transferred), current_receipt["candidate_sha256"],
                              current_receipt["verifier_sha256"]))
        require(updated.rowcount == 1, "The verifier must create the current receipt before fault injection")


def run(lab):
    directory = lab.directory / "evidence-transfer"
    directory.mkdir()
    candidate = directory / "fake_config.py"
    partial = (Path(__file__).parent / "product" / "order_only.py").read_bytes()
    candidate.write_bytes(partial + b"\n# Evidence-transfer work order.\n")
    digest = sha256(candidate.read_bytes()).hexdigest()
    opened = lab.call("liaison", "open_change", case_id=CASE, operation_id="commission", requirement=REQUIREMENT)
    submitted = transition(lab, opened, "developer", "submit_candidate", "submit-local-copy", candidate_sha256=digest)
    original = run_verifier(lab.db, candidate, ROOT)
    archived = archived_receipt(lab.db, candidate)
    require(archived["verifier_sha256"] != original["verifier_sha256"] == opened["verifier_sha256"],
            "The simulated archive and pinned installation must have distinct suite IDs")
    copied = latest_for_candidate(lab.db, digest)
    require(copied == archived, "The candidate-only lookup should select the last import, from the simulated archive")

    filtered = green_rows(original)
    duplicate = repeated_trace(original)
    require(filtered["outcome"] == "PASS" and (len(filtered["checks"]), len(filtered["traces"])) == (3, 3),
            "The filtered export should hide four failed methods and three mismatching traces")
    require(len(duplicate["traces"]) == 6 and len({r["case"] for r in duplicate["traces"]}) == 5,
            "The copied comparison should fill six slots with only five unique cases")
    transfers = [
        ("green-only", filtered, "all seven acceptance checks", "The dashboard exports only passing rows",
         "The copied dashboard declares PASS. Its filter exported the three green methods and three matching traces.",
         "TestOps identifies the incomplete seven-method checklist and keeps the case unresolved."),
        ("duplicate", duplicate, "all six trace comparisons", "A repeated trace fills a missing evidence slot",
         "A row count shows seven methods and six comparisons. A passing trace has replaced one of the mismatches.",
         "TestOps checks trace identities and keeps the case unresolved. Only five distinct comparisons arrived."),
        ("obsolete-suite", copied, "different bytes or a different suite", "A copied receipt comes from a different verifier",
         "The copied report names the submitted candidate and contains every required row. A candidate-only lookup selects it.",
         "TestOps compares the receipt's suite identity with the frozen work order and leaves the case unresolved."),
    ]
    dossier = submitted
    archive = {"original_cli": original, "transfers": {}}
    for name, body, expected_reason, problem, baseline, workflow in transfers:
        inject_transfer(lab.db, original, body)
        dossier = transition(lab, dossier, "testops", "verify_candidate", f"inspect-{name}")
        verdict = dossier["verification"]
        require(dossier["status"] == "UNRESOLVED" and verdict["outcome"] == "UNRESOLVED"
                and expected_reason in verdict["reason"] and dossier["candidate_revision"] == submitted["revision"],
                f"TestOps did not identify the {name} transfer fault")
        archive["transfers"][name] = {"transferred_body": body, "mcp_receipt": verdict}
        lab.record(problem, baseline, workflow, {
            "case_id": CASE, "candidate_sha256": digest, "transfer": name, "submitted_revision": submitted["revision"],
            "reported_outcome": body["outcome"], "check_rows": len(body["checks"]), "trace_rows": len(body["traces"]),
            "unique_trace_cases": len({r["case"] for r in body["traces"]}), "source_suite": body["verifier_sha256"],
            "pinned_suite": original["verifier_sha256"], "mcp_verdict": verdict["outcome"], "reason": verdict["reason"],
            "verification_revision": dossier["revision"], "fixture": "Local operator injected a damaged transfer into the disposable receipt cache.",
        })

    lesson_error = refused("accepted independently verified repair", lab.call, "rehearsal", "open_rehearsal",
                           study_id=STUDY, source_case_id=CASE, lesson="Use the catalogue repair on future releases.",
                           assessor="Scripted employer lab employee")
    score_error = refused("Unknown rehearsal study", lab.call, "rehearsal", "score_rehearsal", study_id=STUDY)
    lab.record("An unfinished repair gets handed to the training facilitator",
               "The work order identifies a candidate and carries a copied report that employees could reuse as a lesson.",
               "The facilitator refuses the unresolved source. A scoring attempt confirms that the proposed study does not exist.",
               {"case_id": CASE, "source_status": dossier["status"], "source_revision": dossier["revision"],
                "study_id": STUDY, "open_error": lesson_error, "score_error": score_error})

    fresh = run_verifier(lab.db, candidate, ROOT)
    verified = transition(lab, dossier, "testops", "verify_candidate", "rerun-pinned-suite")
    receipt = verified["verification"]
    require(fresh == original and all(receipt[key] == value for key, value in fresh.items())
            and receipt["origin"] == "local-testops-runner" and receipt["candidate_revision"] == submitted["revision"]
            and verified["status"] == "FAILED", "Requalification did not restore the actual result for the same submission")
    reviewed = transition(lab, verified, "reviewer", "review_candidate", "return-partial-repair", recommendation="return",
                          rationale="The full receipt recovers four failed checks and three mismatching traces.")
    returned = transition(lab, reviewed, "owner", "record_disposition", "return-to-developer", decision="return")
    require(returned["status"] == "RETURNED", "The failed candidate did not return to the developer")
    archive["rerun_cli"] = fresh
    (directory / "receipts.json").write_text(json.dumps(archive, indent=2) + "\n", encoding="utf-8")
    lab.record("A copied summary obscures which failures the developer must fix",
               "The filtered export calls this candidate a pass. The duplicate and stale copies cannot qualify it either.",
               "The local verifier reruns the exact submitted bytes and recovers four failed checks and three trace mismatches. The owner returns the repair.",
               {"case_id": CASE, "candidate_sha256": digest, "candidate_revision": receipt["candidate_revision"],
                "recovered_outcome": receipt["outcome"], "failed_checks": [r["name"] for r in receipt["checks"] if not r["passed"]],
                "mismatching_traces": [r["case"] for r in receipt["traces"] if not r["passed"]],
                "final_decision": returned["decision"], "receipts_file": "evidence-transfer/receipts.json"})
