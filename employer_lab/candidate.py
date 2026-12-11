"""Qualify an employer's trusted local edit using one frozen source file and a fresh work order."""

from hashlib import sha256
import json
from pathlib import Path
from subprocess import TimeoutExpired, run
import sys

from anti_tsv.change import REQUIREMENT
from employer_lab.handoffs import transition
from employer_lab.runner import ROOT


CASE = "employer-edit"
EXIT_CODES = {"PASS": 0, "FAIL": 1, "UNRESOLVED": 2}


def _save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _run_local(db, candidate):
    """Keep the CLI's receipt, including its reason when it cannot complete the suite."""
    command = [sys.executable, "-B", "-m", "anti_tsv.verifier", "--db", str(db),
               "--candidate", str(candidate)]
    try:
        completed = run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    except TimeoutExpired:
        return {"receipt": None, "error": "The TestOps CLI exceeded the 60-second process deadline."}
    except (OSError, UnicodeError) as error:
        return {"receipt": None, "error": f"The TestOps CLI could not complete: {error}"}
    try:
        receipt = json.loads(completed.stdout)
    except ValueError:
        receipt = None
    evidence = {"exit_code": completed.returncode, "receipt": receipt}
    if completed.stderr:
        evidence["stderr"] = completed.stderr
    if not isinstance(receipt, dict) or receipt.get("outcome") not in ("PASS", "FAIL", "UNRESOLVED"):
        evidence["error"] = "The TestOps CLI did not emit a recognized receipt."
    elif EXIT_CODES[receipt["outcome"]] != completed.returncode:
        evidence["error"] = "The TestOps exit code disagrees with its receipt."
    return evidence


def _matching_evidence(submitted, local, verified):
    evidence = verified["verification"]
    identity = {"candidate_sha256": submitted["candidate_sha256"], "verifier_sha256": submitted["verifier_sha256"]}
    if any(local.get(key) != value or evidence.get(key) != value for key, value in identity.items()):
        return False
    if (evidence["candidate_revision"] != submitted["revision"]
            or evidence["requirement_sha256"] != submitted["requirement_sha256"]):
        return False
    return all(key in local and evidence[key] == local[key] for key in ("outcome", "passed", "checks", "traces"))


def evaluate(lab, path):
    """Return the verdict and file references for a single candidate in a fresh lab directory."""
    source = Path(path).read_bytes()
    digest = sha256(source).hexdigest()
    candidate = lab.directory / "submitted" / "fake_config.py"
    candidate.parent.mkdir()
    candidate.write_bytes(source)
    case = lab.call("liaison", "open_change", case_id=CASE, operation_id="commission", requirement=REQUIREMENT)
    submitted = transition(lab, case, "developer", "submit_candidate", "submit-edit", candidate_sha256=digest)
    execution = _run_local(lab.db, candidate)
    _save(lab.directory / "local-verifier.json", execution)
    local = execution["receipt"]
    verified = None
    reason = execution.get("error")
    if not reason:
        verified = transition(lab, submitted, "testops", "verify_candidate", "verify-submitted-edit")
        if not _matching_evidence(submitted, local, verified):
            reason = "The local and MCP receipts disagree on their source, suite, work order or observations."
    case = verified or submitted
    verdict = "UNRESOLVED" if reason else local["outcome"]
    # A stopped or mismatched run must not enter the owner acceptance path.
    checks = local["checks"] if not reason else []
    traces = local["traces"] if not reason else []
    failed_checks = [row for row in checks if not row["passed"]]
    trace_mismatches = [row for row in traces if not row["passed"]]
    if verdict == "UNRESOLVED":
        reason = reason or local["reason"]
        disposition = "UNRESOLVED"
    else:
        decision = "accept" if verdict == "PASS" else "return"
        if verdict == "PASS":
            reason = f"All {len(checks)} acceptance methods passed and all {len(traces)} reference traces matched."
        else:
            names = [row["name"] for row in failed_checks] + [row["case"] for row in trace_mismatches]
            reason = "The submitted edit failed independent qualification on " + ", ".join(names) + "."
        reviewed = transition(lab, verified, "reviewer", "review_candidate", "review-evidence",
                              recommendation=decision, rationale=reason)
        case = transition(lab, reviewed, "owner", "record_disposition", "dispose-edit", decision=decision)
        disposition = case["status"]

    summary = {
        "case_id": CASE, "candidate_sha256": digest, "verifier_sha256": submitted["verifier_sha256"],
        "candidate_revision": submitted["revision"], "candidate_file": "submitted/fake_config.py",
        "verdict": verdict, "disposition": disposition, "reason": reason,
        "workflow_status": case["status"], "workflow_revision": case["revision"], "next_owner": case["next_owner"],
        "checks": {"passed": len(checks) - len(failed_checks), "total": len(checks)},
        "traces": {"passed": len(traces) - len(trace_mismatches), "total": len(traces)},
        "failed_checks": failed_checks, "trace_mismatches": trace_mismatches,
        "evidence_file": "candidate-evidence.json", "local_verifier_file": "local-verifier.json",
    }
    _save(lab.directory / summary["evidence_file"], {
        **summary, "verification": case["verification"], "review": case["review"], "decision": case["decision"],
    })
    return summary
