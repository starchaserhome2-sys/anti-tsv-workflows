"""Run one engineering shift against the editable ticket and the real role endpoints."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import subprocess
import sys
from threading import Barrier

from anti_tsv.change import REQUIREMENT
from anti_tsv.verifier import FIXTURE
from employer_lab.legacy_desk import LegacyDesk
from employer_lab.runner import LabToolError


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def transition(lab, case, role, tool, operation, **fields):
    """The employee can advance only the revision visible on their handoff."""
    return lab.call(role, tool, case_id=case["case_id"], expected_revision=case["revision"],
                    operation_id=operation, **fields)


def refused(expected, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except LabToolError as error:
        if expected.lower() not in str(error).lower():
            raise AssertionError(f"Expected {expected!r}, received {error}") from error
        return str(error)
    raise AssertionError(f"Operation succeeded unexpectedly; expected {expected!r}")


def issue_work_order(lab, desk):
    desk.open()
    form = desk.read()
    form["scope"] = "reference_config.py"
    desk.submit(form, "latest/fake_config.py")

    case_id = "desk-shift"
    changed_scope = refused("exactly", lab.call, "liaison", "open_change", case_id=case_id,
                            operation_id="widen", requirement=REQUIREMENT, scope="reference_config.py")
    case = lab.call("liaison", "open_change", case_id=case_id,
                    operation_id="commission", requirement=REQUIREMENT)
    mutable_name = refused("candidate_sha256", transition, lab, case, "developer", "submit_candidate",
                           "by-name", candidate_sha256="latest/fake_config.py")
    require(case["next_owner"] == "developer" and case["criteria"]["scope"].startswith("Replace only fake_config.py"),
            "The dispatch lost its scoped requirement")
    unchanged = lab.call("developer", "read_change", case_id=case_id)
    require(unchanged == case, "Rejected arguments changed the work order")
    lab.record("Scope drift and a moving file name",
               "The editable ticket redirected the work to the reference and accepted a file alias.",
               "The liaison pinned the approved scope and suite. The developer must identify the candidate bytes.",
               {"case_id": case_id, "legacy_scope": desk.read()["scope"],
                "legacy_candidate": desk.read()["candidate"], "scope": case["criteria"]["scope"],
                "requirement_sha256": case["requirement_sha256"], "suite_sha256": case["verifier_sha256"],
                "scope_error": changed_scope, "alias_error": mutable_name, "revision": unchanged["revision"]})
    return case


def submit_and_retry(lab, desk, opened, digest):
    candidate = transition(lab, opened, "developer", "submit_candidate", "submit-custom", candidate_sha256=digest)
    delivered = len(desk.read()["testops_queue"])
    for _ in range(2):
        desk.submit(desk.read(), digest)
    duplicate = transition(lab, opened, "developer", "submit_candidate", "submit-custom", candidate_sha256=digest)
    changed_request = refused("different request", transition, lab, opened, "developer", "submit_candidate",
                              "submit-custom", candidate_sha256=opened["examples"]["seed"])
    current = lab.call("testops", "read_change", case_id=opened["case_id"])
    require(duplicate == candidate == current and len(desk.read()["testops_queue"]) == delivered + 2,
            "The duplicate submission did not exhibit the expected difference")
    lab.record("A lost acknowledgment triggers a second submission",
               "Two button presses queued the same candidate twice for TestOps.",
               "An exact retry returned the original revision. Reusing its operation ID for changed bytes was refused.",
               {"case_id": current["case_id"], "legacy_new_requests": 2, "mcp_submission_events": sum(
                   event["action"] == "submit_candidate" for event in current["history"]),
                "original_revision": candidate["revision"], "retry_revision": duplicate["revision"],
                "candidate_sha256": digest, "conflict": changed_request})

    require(desk.sign_off("developer"), "The baseline no longer accepts the developer's sign-off")
    self_check = refused("role", transition, lab, candidate, "developer", "verify_candidate", "self-check")
    self_approval = refused("role", transition, lab, candidate, "developer", "record_disposition",
                            "self-approve", decision="accept")
    require(lab.call("reviewer", "read_change", case_id=current["case_id"]) == current,
            "An unauthorized action changed the submitted candidate")
    lab.record("The author signs off their own candidate",
               "The ticket accepted the developer's name as its approver.",
               "The fixed developer endpoint exposed neither independent verification nor owner disposition.",
               {"case_id": current["case_id"], "legacy_signed_by": desk.read()["signed_by"],
                "legacy_status": desk.read()["status"], "mcp_status": current["status"],
                "next_owner": current["next_owner"], "verification_error": self_check, "decision_error": self_approval})
    return candidate


def qualify_late_receipt(lab, desk, candidate, source):
    missing = transition(lab, candidate, "testops", "verify_candidate", "lookup")
    supplied_pass = refused("exactly", transition, lab, missing, "testops", "verify_candidate",
                            "supplied-checkbox", passed=True)
    denial = refused("passing receipt", transition, lab, missing, "reviewer", "review_candidate",
                     "recommend-too-soon", recommendation="accept", rationale="No failed checks on the ticket.")
    require(missing["status"] == "UNRESOLVED" and missing["next_owner"] == "testops"
            and missing["verification"]["checks"] == [], "Missing evidence did not stay with TestOps")
    require(desk.read()["checks"] == [] and desk.sign_off("owner"), "Empty baseline checks should allow sign-off")
    waiting = missing
    # Five shift checks take place before the operator delivers the receipt.
    # These become real superseded journal entries for the history exercise below.
    for index in range(5):
        waiting = transition(lab, waiting, "testops", "verify_candidate", f"waiting-{index + 1}")
        require(waiting["status"] == "UNRESOLVED", "An absent local receipt unexpectedly passed")
    run = subprocess.run([sys.executable, "-B", "-m", "anti_tsv.verifier", "--db", str(lab.db),
                          "--candidate", str(source)], capture_output=True, text=True, check=True, timeout=60)
    receipt = json.loads(run.stdout)
    verified = transition(lab, waiting, "testops", "verify_candidate", "receive-operator-receipt")
    proof = verified["verification"]
    require(verified["status"] == "VERIFIED" and proof["origin"] == "local-testops-runner"
            and proof["candidate_sha256"] == receipt["candidate_sha256"] == candidate["candidate_sha256"]
            and proof["candidate_revision"] == candidate["revision"], "Recovered evidence was not bound to the submission")
    desk.mark_checks(["PASS" for row in proof["checks"] if row["passed"]])
    lab.record("No TestOps receipt has arrived",
               "An empty checklist qualified the legacy ticket for sign-off.",
               "TestOps retained the unresolved case. Running the verifier on the submitted local file unblocked review.",
               {"case_id": verified["case_id"], "missing_revision": missing["revision"],
                "missing_reason": missing["verification"]["reason"], "early_endorsement_error": denial,
                "caller_supplied_pass_error": supplied_pass,
                "qualified_revision": verified["revision"], "candidate_revision": proof["candidate_revision"],
                "candidate_sha256": proof["candidate_sha256"], "origin": proof["origin"],
                "acceptance_checks": len(proof["checks"]), "trace_pairs": len(proof["traces"])})
    return missing, verified


def require_review(lab, desk, verified):
    reason = "The repair passed the observer suite. Attach the rollout observations requested for this handoff."
    desk.recommend("return", reason)
    require(desk.sign_off("owner"), "The baseline unexpectedly enforced the reviewer's return")
    blank = refused("rationale", transition, lab, verified, "reviewer", "review_candidate", "blank-review",
                    recommendation="return", rationale="  ")
    reviewed = transition(lab, verified, "reviewer", "review_candidate", "ask-for-observations",
                          recommendation="return", rationale=reason)
    bypass = refused("endorsement", transition, lab, reviewed, "owner", "record_disposition",
                     "override-review", decision="accept")
    returned = transition(lab, reviewed, "owner", "record_disposition", "return-to-coder", decision="return")
    require(returned["status"] == "RETURNED" and returned["next_owner"] == "developer",
            "The qualified candidate bypassed the reviewer's recommendation")
    lab.record("A passing check hides a reviewer's return",
               "The legacy owner accepted a ticket carrying a return recommendation.",
               "The reviewer supplied a reason tied to the receipt. The owner returned the work to its developer.",
               {"case_id": returned["case_id"], "legacy_recommendation": desk.read()["review"]["decision"],
                "legacy_status": desk.read()["status"], "rationale": returned["review"]["rationale"],
                "reviewed_receipt_sha256": returned["review"]["receipt_sha256"], "status": returned["status"],
                "next_owner": returned["next_owner"], "blank_rationale_error": blank, "override_error": bypass})
    return returned


def replace_candidate(lab, desk, returned, prior):
    seed = returned["examples"]["seed"]
    desk.submit(desk.read(), seed)
    require(desk.read()["checks"] == ["PASS"] * 7 and desk.sign_off("owner"),
            "The baseline failed to reproduce the inherited green checklist")
    submitted = transition(lab, returned, "developer", "submit_candidate", "wrong-revision", candidate_sha256=seed)
    stale = refused("stale revision", transition, lab, prior, "reviewer", "review_candidate", "stale-endorsement",
                    recommendation="accept", rationale="My previous check passed.")
    require(submitted["verification"] is None and submitted["review"] is None and submitted["decision"] is None,
            "Resubmission inherited a prior decision")
    failed = transition(lab, submitted, "testops", "verify_candidate", "check-replacement")
    require(failed["status"] == "FAILED" and failed["verification"]["candidate_sha256"] == seed,
            "The substituted seed was accepted under the previous receipt")
    lab.record("Green evidence follows a substituted candidate",
               "Seven green boxes survived resubmission. The desk signed off different, defective bytes.",
               "A superseded reviewer was refused. Submission cleared the previous evidence and the replacement failed.",
               {"case_id": failed["case_id"], "old_passing_sha256": prior["candidate_sha256"],
                "substituted_sha256": seed, "legacy_signoff": desk.read()["status"], "stale_error": stale,
                "replacement_candidate_revision": submitted["revision"], "mcp_outcome": failed["verification"]["outcome"],
                "failed_checks": [row["name"] for row in failed["verification"]["checks"] if not row["passed"]]})
    review = transition(lab, failed, "reviewer", "review_candidate", "review-replacement",
                        recommendation="return", rationale="The trace commits an observer before all votes are in.")
    rework = transition(lab, review, "owner", "record_disposition", "return-replacement", decision="return")
    final = transition(lab, rework, "developer", "submit_candidate", "submit-final",
                       candidate_sha256=rework["examples"]["repair"])
    checked = transition(lab, final, "testops", "verify_candidate", "check-final")
    endorsed = transition(lab, checked, "reviewer", "review_candidate", "endorse-final",
                          recommendation="accept", rationale="All seven checks and six reference traces agree.")
    return transition(lab, endorsed, "owner", "record_disposition", "accept-final", decision="accept")


def recover_history(lab, desk, opened, missing, accepted):
    latest = lab.call("developer", "read_change", case_id=accepted["case_id"])
    old = lab.call("reviewer", "read_revision", case_id=accepted["case_id"], revision=missing["revision"])
    require(accepted == latest and latest["status"] == "ACCEPTED" and latest["next_owner"] is None,
            "The next session did not recover the accepted work order")
    require(latest["history_start_revision"] > missing["revision"] and old == missing,
            "The earlier receipt must be outside the current history window and recoverable by revision")
    replay = lab.call("liaison", "open_change", case_id=opened["case_id"], operation_id="commission",
                      requirement=REQUIREMENT)
    require(replay == opened and lab.call("owner", "read_change", case_id=latest["case_id"]) == latest,
            "Retrying the old commission changed a later decision")
    require("verification" not in desk.read() and "revision" not in desk.read(), "The legacy desk retained prior evidence")
    lab.record("The next shift cannot reconstruct an earlier decision",
               "Reopening the editable ticket recovered only the latest form and its outgoing queue.",
               "A fresh process recovered the accepted dossier. A revision lookup retrieved the original missing-evidence receipt.",
               {"case_id": accepted["case_id"], "final_revision": latest["revision"], "final_status": latest["status"],
                "history_total": latest["history_total"], "visible_from_revision": latest["history_start_revision"],
                "lookup_revision": old["revision"], "commission_replay_revision": replay["revision"],
                "recovered_verdict": old["verification"]["outcome"],
                "recovered_next_owner": old["next_owner"], "recovered_reason": old["verification"]["reason"]})


def concurrent_edits(lab):
    desk = LegacyDesk(lab.directory / "concurrent-ticket.json")
    desk.open()
    case = lab.call("liaison", "open_change", case_id="desk-concurrent",
                    operation_id="commission", requirement=REQUIREMENT)
    digests = [case["examples"]["seed"], case["examples"]["repair"]]
    # Both editors read before either saves. This schedules the lost update deterministically.
    first, second = desk.read(), desk.read()
    desk.submit(first, digests[0])
    desk.submit(second, digests[1])
    require(desk.read()["testops_queue"] == [digests[1]], "The baseline no longer loses the first queued candidate")
    ready = Barrier(2, timeout=30)

    def submit(entry):
        index, digest = entry
        ready.wait()
        try:
            snapshot = transition(lab, case, "developer", "submit_candidate", f"competing-{index}", candidate_sha256=digest)
        except LabToolError as error:
            if "stale revision" not in str(error).lower():
                raise
            return {"candidate_sha256": digest, "refusal": str(error)}
        return {"candidate_sha256": digest, "recorded_revision": snapshot["revision"]}

    with ThreadPoolExecutor(max_workers=2) as workers:
        submissions = list(workers.map(submit, enumerate(digests)))
    winners = [row for row in submissions if "recorded_revision" in row]
    latest = lab.call("testops", "read_change", case_id=case["case_id"])
    require(len(winners) == 1 and latest["candidate_sha256"] == winners[0]["candidate_sha256"]
            and latest["revision"] == 2, "Concurrent clients produced an inconsistent handoff")
    lab.record("Two developers submit from the same work order",
               "Both stale forms saved successfully. One candidate vanished from the TestOps queue.",
               "Two real MCP clients raced on revision 1. One submission advanced to revision 2 and one received a stale-revision error.",
               {"case_id": case["case_id"], "legacy_acknowledged_submissions": 2,
                "legacy_remaining_queue": desk.read()["testops_queue"], "mcp_submissions": submissions,
                "persisted_candidate_sha256": latest["candidate_sha256"], "revision": latest["revision"]})


def run(lab):
    desk = LegacyDesk(lab.directory / "editable-ticket.json")
    opened = issue_work_order(lab, desk)
    # Different exact bytes force a custom TestOps receipt while retaining the known repair's behavior.
    source = lab.directory / "shift-workspace" / "fake_config.py"
    source.parent.mkdir(exist_ok=True)
    source.write_bytes((FIXTURE / "repair.py").read_bytes() + b"\n# Release desk commissioning example.\n")
    candidate = submit_and_retry(lab, desk, opened, sha256(source.read_bytes()).hexdigest())
    missing, verified = qualify_late_receipt(lab, desk, candidate, source)
    returned = require_review(lab, desk, verified)
    accepted = replace_candidate(lab, desk, returned, verified)
    recover_history(lab, desk, opened, missing, accepted)
    concurrent_edits(lab)
