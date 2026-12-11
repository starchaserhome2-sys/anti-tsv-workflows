"""Replay the Dots calendar qualification and optional paired Codex study."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from anti_tsv.server import CURRENT, PREFIX, ROLES, StdioPeer, serve
from research.rehearsal.run_codex import SKILL_FILE, run_arm

from .profile import DotsCalendarProfile


ROOT = Path(__file__).resolve().parents[2]
MODULE = "research.dots_calendar.run"
CASE = "dots-calendar"
LESSON = (
    "A candidate preserved the observed starts and the exact missing interval "
    "while declaring coverage complete. Check the final verdict against the "
    "calendar and observations together. A closure can legitimately have no bars, "
    "and an unknown calendar cannot establish data completeness."
)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def server_args(checkout, db, role):
    return ["-B", "-m", MODULE, "serve", "--checkout", str(checkout), "--db", str(db), "--role", role]


def call(checkout, db, role, tool, args):
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "_meta": {PREFIX + "protocolVersion": CURRENT, PREFIX + "clientCapabilities": {}},
        "name": tool, "arguments": args}}
    run = subprocess.run([sys.executable, *server_args(checkout, db, role)], cwd=ROOT,
                         input=json.dumps(request) + "\n", capture_output=True, text=True,
                         encoding="utf-8", timeout=120, check=True)
    message = json.loads(run.stdout)
    if "error" in message or message["result"].get("isError"):
        raise RuntimeError(f"{role}/{tool} failed: {str(message)[:900]}")
    return message["result"]["structuredContent"]


def qualify(checkout, db):
    receipts = []
    def step(role, name, args):
        value = call(checkout, db, role, name, {"case_id": CASE, **args})
        row = {"role": role, "tool": name, "status": value["status"], "revision": value["revision"],
               "next_owner": value["next_owner"], "response_sha256": digest(value)}
        if name == "verify_candidate":
            evidence = value["verification"]
            row.update(candidate_sha256=value["candidate_sha256"], outcome=evidence["outcome"],
                       passed=sum(check["passed"] for check in evidence["checks"]),
                       checks=len(evidence["checks"]),
                       failed=[check["name"] for check in evidence["checks"] if not check["passed"]])
        receipts.append(row)
        return value

    case = step("liaison", "open_change", {"operation_id": "issue", "requirement": "dots-calendar-coverage-v1"})
    examples = case["examples"]
    candidates = [
        ("archived", "return", "The later timezone regressions reveal errors in the archived implementation."),
        ("seed", "return", "The missing-open-bars test rejects a complete verdict for an incomplete interval."),
        ("repair", "accept", "The maintained candidate passed both native suites on the exact submitted bytes."),
    ]
    failed_revisions = []
    for key, decision, reason in candidates:
        case = step("developer", "submit_candidate", {"expected_revision": case["revision"],
                    "operation_id": f"submit-{key}", "candidate_sha256": examples[key]})
        case = step("testops", "verify_candidate", {"expected_revision": case["revision"],
                    "operation_id": f"verify-{key}"})
        evidence = case["verification"]
        if evidence["outcome"] != ("PASS" if decision == "accept" else "FAIL") or len(evidence["checks"]) != 24:
            raise RuntimeError(f"Unexpected native evidence for {key}: {evidence['outcome']}")
        if decision == "return":
            failed_revisions.append(case["revision"])
        case = step("reviewer", "review_candidate", {"expected_revision": case["revision"],
                    "operation_id": f"review-{key}", "recommendation": decision, "rationale": reason})
        case = step("owner", "record_disposition", {"expected_revision": case["revision"],
                    "operation_id": f"decide-{key}", "decision": decision})
    resumed = step("developer", "read_change", {})
    if resumed != case or resumed["status"] != "ACCEPTED":
        raise RuntimeError("A fresh process failed to recover the accepted revision")
    for revision in failed_revisions:
        if step("reviewer", "read_revision", {"revision": revision})["status"] != "FAILED":
            raise RuntimeError("A failed revision was lost")
    return {"requirement": case["requirement"], "examples": examples,
            "requirement_sha256": case["requirement_sha256"], "suite_sha256": case["verifier_sha256"],
            "owner_decision": case["decision"], "accepted_revision": case["revision"], "calls": receipts}


def study(checkout, db, working, model):
    info = {"study_id": "transfer"}
    skill = SKILL_FILE.read_text(encoding="utf-8")
    brief = f"Codex {model}, medium reasoning, separate fresh sessions, at most ten tool calls each."
    opened = call(checkout, db, "rehearsal", "open_rehearsal",
                  {**info, "source_case_id": CASE, "lesson": LESSON, "assessor": brief})
    packets, sessions = {}, {}
    for arm in ("baseline", "lesson"):
        role = "rehearsal-" + arm
        packet = call(checkout, db, role, "read_trial", {**info, "condition": arm})
        if ("prior_lesson" in packet) != (arm == "lesson") or packet["submitted"]:
            raise RuntimeError("Unexpected prior context or existing judgment")
        packets[arm] = packet
    shared = ("instructions", "incidents", "assessor")
    if any(packets["baseline"][k] != packets["lesson"][k] for k in shared):
        raise RuntimeError("Reviewers received different shared inputs")
    for arm in ("baseline", "lesson"):
        args = server_args(checkout, db, "rehearsal-" + arm)
        sessions[arm] = run_arm(working, db, arm, model, skill, server_args=args)
    score = call(checkout, db, "rehearsal", "score_rehearsal", info)
    if sum(score["frozen"].values()) != 10 or score["stage"] != "SCORED":
        raise RuntimeError("The scorecard is incomplete")
    return {"model_requested": model, "codex": subprocess.check_output(["codex", "--version"], text=True).strip(),
            "arm_order": ["baseline", "lesson"], "source": opened["source"], "skill_sha256": sha256(skill.encode()).hexdigest(),
            "shared_brief": {key: packets["baseline"][key] for key in shared}, "session_receipts": sessions,
            "scorecard": score}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    server = modes.add_parser("serve", help="Launch one Dots calendar MCP endpoint")
    server.add_argument("--role", choices=ROLES, required=True)
    server.add_argument("--db", type=Path, required=True)
    replay = modes.add_parser("replay", help="Run role handoffs and optionally score fresh Codex sessions")
    replay.add_argument("--model", help="Run the five-incident paired Codex study with this model")
    replay.add_argument("--output", type=Path, required=True, help="Create a new JSON result file")
    for command in (server, replay):
        command.add_argument("--checkout", required=True, type=Path, help="Trusted Dots-MLQAHFTSS checkout")
    args = parser.parse_args()
    checkout = args.checkout.resolve(strict=True)
    if args.mode == "serve":
        serve(StdioPeer(args.db, args.role, profile=DotsCalendarProfile(checkout)),
              sys.stdin.buffer, sys.stdout.buffer)
        return
    if args.output.exists():
        parser.error("Choose a new output file")
    with TemporaryDirectory(prefix="dots-qualification-") as temp:
        work = Path(temp)
        db = work / "study.sqlite"
        result = {"captured_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "qualification": qualify(checkout, db)}
        if args.model:
            result["rehearsal"] = study(checkout, db, work, args.model)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2)
            out.write("\n")
        print(f"Recorded the Dots qualification at revision {result['qualification']['accepted_revision']}")


if __name__ == "__main__":
    main()
