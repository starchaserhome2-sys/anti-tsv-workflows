"""Employee handoffs and independent repair qualification for the TSV config fake."""

from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from .contracts import IDENTIFIER, REVISION, choices, fields, prose, validate
from .verifier import builtin_candidates, suite_identity, verify


REQUIREMENT = "config-observer-parity-v1"
CRITERIA = {
    "scope": "Replace only fake_config.py in the TSV configuration pilot.",
    "order": "Every observer validates before the first commit. Publish only after all commits.",
    "validation": "A rejection or validation exception aborts without publishing or committing.",
    "compensation": "On commit failure, compensate previously successful observers in registration order.",
    "isolation": "Isolate staged configuration and each validation and commit payload by deep copy.",
    "verification": "Seven independent acceptance methods and six full trace comparisons must pass.",
}
ROLES = {"liaison", "developer", "testops", "reviewer", "owner"}
WRITE = {"case_id": IDENTIFIER, "operation_id": IDENTIFIER}
EDIT = {**WRITE, "expected_revision": REVISION}
DECISION = choices("accept", "return")
TOOL_CATALOG = {
    "open_change": (
        "liaison", "Freeze the TSV config fake repair work order and dispatch it to the developer.",
        fields(**WRITE, requirement=choices(REQUIREMENT)),
    ),
    "submit_candidate": (
        "developer", "Submit the SHA-256 of the scoped fake_config.py for independent qualification.",
        fields(**EDIT, candidate_sha256={"type": "string", "minLength": 64, "maxLength": 64,
                                        "pattern": "^[0-9a-f]{64}$"}),
    ),
    "verify_candidate": (
        "testops", "Qualify the submitted bytes against the pinned pilot suite and record the receipt.",
        fields(**EDIT),
    ),
    "review_candidate": (
        "reviewer", "Review the current receipt. Recommend return for missing evidence or a failed candidate.",
        fields(**EDIT, recommendation=DECISION, rationale=prose(1200)),
    ),
    "record_disposition": (
        "owner", "Accept a qualifying reviewed repair or return it to the developer for rework.",
        fields(**EDIT, decision=DECISION),
    ),
    "read_change": (
        None, "Read the current repair dossier, recent handoffs and next owner.",
        fields(case_id=IDENTIFIER),
    ),
    "read_revision": (
        None, "Recover a prior immutable dossier, including the full evidence recorded at that revision.",
        fields(case_id=IDENTIFIER, revision=REVISION),
    ),
}
HISTORY_WINDOW = 16
SCHEMA = """CREATE TABLE IF NOT EXISTS config_parity_events (
    case_id TEXT NOT NULL, revision INTEGER NOT NULL, operation_id TEXT NOT NULL,
    action TEXT NOT NULL, actor TEXT NOT NULL, arguments TEXT NOT NULL, snapshot TEXT NOT NULL,
    PRIMARY KEY (case_id, revision), UNIQUE (case_id, operation_id)
)"""
NEXT_OWNER = {
    "OPEN": "developer", "SUBMITTED": "testops", "UNRESOLVED": "testops",
    "FAILED": "reviewer", "VERIFIED": "reviewer", "REVIEWED": "owner",
    "RETURNED": "developer", "ACCEPTED": None,
}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value):
    return sha256(_json(value).encode("utf-8")).hexdigest()


def tool_catalog(profile=None):
    if profile is None:
        return TOOL_CATALOG
    validate(profile.requirement, IDENTIFIER, "profile.requirement")
    if profile.requirement == REQUIREMENT:
        raise ValueError("A custom profile must have its own requirement ID.")
    catalog = TOOL_CATALOG.copy()
    catalog["open_change"] = ("liaison", "Freeze the scoped work order and dispatch it to the developer.",
                              fields(**WRITE, requirement=choices(profile.requirement)))
    catalog["submit_candidate"] = ("developer", "Submit the candidate SHA-256 for independent qualification.",
                                   TOOL_CATALOG["submit_candidate"][2])
    return catalog


def check_profile(snapshot, profile):
    """Prevent a different configured application from resuming this case or study."""
    requirement = snapshot.get("requirement", REQUIREMENT)  # Older study sources omit the ID.
    if profile is None:
        matches = requirement == REQUIREMENT
    else:
        matches = (requirement == profile.requirement and requirement != REQUIREMENT
                   and snapshot["requirement_sha256"] ==
                   _digest([profile.requirement, profile.criteria, profile.suite_identity()]))
    if not matches:
        raise ValueError("The recorded work belongs to another requirement or verifier profile.")


def _new_case(case_id, profile):
    requirement = REQUIREMENT if profile is None else profile.requirement
    criteria = CRITERIA if profile is None else profile.criteria
    identity = suite_identity() if profile is None else profile.suite_identity()
    examples = builtin_candidates() if profile is None else profile.builtin_candidates()
    return {
        "case_id": case_id, "revision": 1, "status": "OPEN", "next_owner": "developer",
        "requirement": requirement, "criteria": criteria.copy(), "verifier_sha256": identity,
        "requirement_sha256": _digest([requirement, criteria, identity]),
        "examples": examples, "candidate_sha256": None, "candidate_revision": None,
        "verification": None, "review": None, "decision": None,
    }


def _require_stage(case, *stages):
    if case["status"] not in stages:
        raise ValueError(f"This transition requires {' or '.join(stages)}. Current stage is {case['status']}.")


def _check_evidence(case):
    evidence = case["verification"]
    if (evidence is None
            or evidence["candidate_sha256"] != case["candidate_sha256"]
            or evidence["candidate_revision"] != case["candidate_revision"]
            or evidence["verifier_sha256"] != case["verifier_sha256"]
            or evidence["requirement_sha256"] != case["requirement_sha256"]):
        raise ValueError("The receipt does not match the submitted revision, requirement and suite.")
    return evidence


def _advance(db, case, name, args, profile):
    if args["expected_revision"] != case["revision"]:
        raise ValueError(f"Stale revision. Current revision is {case['revision']}.")
    if name == "submit_candidate":
        _require_stage(case, "OPEN", "RETURNED")
        case.update(status="SUBMITTED", candidate_sha256=args["candidate_sha256"],
                    candidate_revision=case["revision"] + 1, verification=None, review=None, decision=None)
    elif name == "verify_candidate":
        _require_stage(case, "SUBMITTED", "UNRESOLVED")
        identity = suite_identity() if profile is None else profile.suite_identity()
        if identity != case["verifier_sha256"]:
            raise ValueError("The installed verifier differs from the frozen work order. Use its pinned version.")
        qualify = verify if profile is None else profile.verify
        result = qualify(db, case["candidate_sha256"])
        if (not isinstance(result, dict) or result.get("candidate_sha256") != case["candidate_sha256"] or
                result.get("verifier_sha256") != identity or
                result.get("outcome") not in ("PASS", "FAIL", "UNRESOLVED") or
                result.get("passed") is not (result["outcome"] == "PASS")):
            raise ValueError("Verifier receipt has inconsistent identity or disposition.")
        case["verification"] = {**result, "candidate_revision": case["candidate_revision"],
                                "requirement_sha256": case["requirement_sha256"]}
        case["status"] = {"PASS": "VERIFIED", "FAIL": "FAILED", "UNRESOLVED": "UNRESOLVED"}[result["outcome"]]
    elif name == "review_candidate":
        _require_stage(case, "FAILED", "VERIFIED", "UNRESOLVED")
        evidence = _check_evidence(case)
        if args["recommendation"] == "accept" and not evidence["passed"]:
            raise ValueError("Only a passing receipt can support an acceptance recommendation.")
        if not args["rationale"].strip():
            raise ValueError("The reviewer must supply a rationale.")
        case["review"] = {"recommendation": args["recommendation"], "rationale": args["rationale"],
                          "receipt_sha256": _digest(evidence)}
        case["status"] = "REVIEWED"
    elif name == "record_disposition":
        _require_stage(case, "REVIEWED")
        evidence = _check_evidence(case)
        if case["review"]["receipt_sha256"] != _digest(evidence):
            raise ValueError("The reviewer examined a different receipt.")
        if args["decision"] == "accept" and (not evidence["passed"] or case["review"]["recommendation"] != "accept"):
            raise ValueError("Acceptance requires both a passing receipt and the reviewer's endorsement.")
        case["decision"] = args["decision"]
        case["status"] = "ACCEPTED" if args["decision"] == "accept" else "RETURNED"
    case["next_owner"] = NEXT_OWNER[case["status"]]
    case["revision"] += 1
    return case


def _dossier(db, case):
    history = []
    first = max(1, case["revision"] - HISTORY_WINDOW + 1)
    for event in db.execute(
        "SELECT revision, operation_id, action, actor, snapshot FROM config_parity_events "
        "WHERE case_id = ? AND revision BETWEEN ? AND ? ORDER BY revision",
        (case["case_id"], first, case["revision"]),
    ):
        snap = json.loads(event["snapshot"])
        entry = {key: snap[key] for key in ("status", "next_owner", "requirement_sha256", "candidate_sha256")}
        entry.update(revision=event["revision"], operation_id=event["operation_id"],
                     action=event["action"], role=event["actor"])
        if event["action"] == "verify_candidate":
            entry["verification"] = {key: snap["verification"][key] for key in
                                     ("outcome", "passed", "candidate_revision", "verifier_sha256")}
        elif event["action"] == "review_candidate":
            entry.update(snap["review"])
        elif event["action"] == "record_disposition":
            entry["decision"] = snap["decision"]
        history.append(entry)
    return {**case, "history": history, "history_start_revision": first, "history_total": case["revision"]}


def dispatch(db_path, role, name, args, *, profile=None):
    """Execute as the configured local role and replay identical writes at their original revision."""
    if role not in ROLES or name not in TOOL_CATALOG:
        raise ValueError("Unknown repair role or tool.")
    writer, _, schema = tool_catalog(profile)[name]
    if writer and role != writer:
        raise ValueError(f"Only {writer} can perform {name}.")
    validate(args, schema)
    case_id = args["case_id"]
    with closing(sqlite3.connect(db_path, timeout=30)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute(SCHEMA)
        db.execute("BEGIN" if writer is None else "BEGIN IMMEDIATE")
        if name == "read_revision":
            event = db.execute(
                "SELECT snapshot FROM config_parity_events WHERE case_id = ? AND revision = ?",
                (case_id, args["revision"]),
            ).fetchone()
            if event is None:
                raise ValueError("Unknown case revision.")
            case = json.loads(event["snapshot"])
            check_profile(case, profile)
            return _dossier(db, case)
        latest = db.execute(
            "SELECT snapshot FROM config_parity_events WHERE case_id = ? ORDER BY revision DESC LIMIT 1",
            (case_id,),
        ).fetchone()
        case = json.loads(latest["snapshot"]) if latest else None
        if case is not None:
            check_profile(case, profile)
        if name == "read_change":
            if latest is None:
                raise ValueError("Unknown case.")
            return _dossier(db, case)
        arguments = _json(args)
        previous = db.execute(
            "SELECT actor, action, arguments, snapshot FROM config_parity_events "
            "WHERE case_id = ? AND operation_id = ?", (case_id, args["operation_id"]),
        ).fetchone()
        if previous:
            if (role, name, arguments) != (previous["actor"], previous["action"], previous["arguments"]):
                raise ValueError("operation_id already identifies a different request.")
            return _dossier(db, json.loads(previous["snapshot"]))
        if name == "open_change":
            if latest:
                raise ValueError("Case already exists.")
            case = _new_case(case_id, profile)
        else:
            if latest is None:
                raise ValueError("Unknown case.")
            case = _advance(db, case, name, args, profile)
        db.execute(
            "INSERT INTO config_parity_events VALUES (?, ?, ?, ?, ?, ?, ?)",
            (case_id, case["revision"], args["operation_id"], name, role, arguments, _json(case)),
        )
        return _dossier(db, case)
