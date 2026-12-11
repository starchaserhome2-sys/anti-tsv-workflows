"""TestOps transfer study. Pin an accepted repair, freeze responses, then score."""

import hashlib
import json
import sqlite3
from contextlib import closing

from .change import dispatch as read_workflow
from .change import REQUIREMENT
from .contracts import IDENTIFIER, choices, fields, prose, validate
from .rehearsal_cases import INSTRUCTIONS, RUBRIC, adjudicate, incidents


CONDITIONS = ("baseline", "lesson")
FACILITATOR = "rehearsal"
TRIAL_ROLES = (FACILITATOR, "rehearsal-baseline", "rehearsal-lesson")
STUDY = {"study_id": IDENTIFIER}
ARM = {**STUDY, "condition": choices(*CONDITIONS)}
TOOL_CATALOG = {
    "open_rehearsal": (
        FACILITATOR, "Freeze a lesson from an accepted repair. Record the assessor model, prompt and time budget.",
        fields(**STUDY, source_case_id=IDENTIFIER, lesson=prose(), assessor=prose())),
    "read_trial": (
        TRIAL_ROLES, "Receive incident packets with the assigned context. Resume by checking submitted IDs.",
        fields(**ARM)),
    "submit_judgment": (
        TRIAL_ROLES, "Freeze one release judgment and its supporting observation for one incident.",
        fields(**ARM, incident_id=IDENTIFIER, decision=choices("accept", "hold"), reason=prose())),
    "score_rehearsal": (
        FACILITATOR, "Score both conditions together once every judgment is frozen. Show paired differences.",
        fields(**STUDY)),
    "read_rehearsal": (
        FACILITATOR, "Read the study's source receipt, pinned rubric and progress without unblinding judgments.",
        fields(**STUDY)),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS rehearsal_studies (
    study_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    lesson TEXT NOT NULL,
    assessor TEXT NOT NULL,
    suite TEXT NOT NULL,
    rubric TEXT NOT NULL,
    suite_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rehearsal_judgments (
    study_id TEXT NOT NULL REFERENCES rehearsal_studies(study_id),
    condition TEXT NOT NULL CHECK (condition IN ('baseline', 'lesson')),
    incident_id TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('hold','accept')),
    reason TEXT NOT NULL,
    PRIMARY KEY(study_id, condition, incident_id)
);
CREATE TABLE IF NOT EXISTS rehearsal_scores (
    study_id TEXT PRIMARY KEY REFERENCES rehearsal_studies(study_id),
    scorecard TEXT NOT NULL
);
"""


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _source(db_path, source_id):
    case = read_workflow(db_path, "owner", "read_change", {"case_id": source_id})
    receipt = case.get("verification") or {}
    if case["requirement"] != REQUIREMENT or case["status"] != "ACCEPTED" or receipt.get("passed") is not True:
        raise ValueError("The lesson must cite an accepted independently verified repair.")
    source = {key: case[key] for key in ("case_id", "revision", "requirement_sha256", "candidate_sha256",
                                        "verifier_sha256", "candidate_revision")}
    source["reviewed_receipt_sha256"] = case["review"]["receipt_sha256"]
    return source


def _freeze_study(db, args, source):
    study_id = args["study_id"]
    source_json = _encode(source)
    existing = db.execute("SELECT * FROM rehearsal_studies WHERE study_id = ?", (study_id,)).fetchone()
    if existing:
        if (existing["source"], existing["assessor"], existing["lesson"]) != (
            source_json, args["assessor"], args["lesson"]
        ):
            raise ValueError("Study already exists with different source, assessor or lesson.")
        return
    packets = incidents()
    suite = _encode({"instructions": INSTRUCTIONS, "packets": packets,
                    "answers": {p["incident_id"]: adjudicate(p) for p in packets}})
    suite_hash = hashlib.sha256(suite.encode()).hexdigest()
    db.execute("INSERT INTO rehearsal_studies VALUES (?, ?, ?, ?, ?, ?, ?)",
               (study_id, source_json, args["lesson"], args["assessor"], suite, RUBRIC, suite_hash))


def _submit(db, args, suite):
    incident_id = args["incident_id"]
    if incident_id not in suite["answers"]:
        raise ValueError("Unknown incident for this study.")
    key = (args["study_id"], args["condition"], incident_id)
    observation = (args["decision"], args["reason"])
    existing = db.execute(
        "SELECT decision, reason FROM rehearsal_judgments WHERE study_id=? AND condition=? AND incident_id=?",
        key).fetchone()
    if existing and tuple(existing) != observation:
        raise ValueError("A frozen judgment cannot be changed.")
    if not existing:
        db.execute("INSERT INTO rehearsal_judgments VALUES (?, ?, ?, ?, ?)", (*key, *observation))
    return {"study_id": args["study_id"], "condition": args["condition"],
            "incident_id": incident_id, "frozen": True}


def _paired_results(suite, judgments):
    indexed = {(j["incident_id"], j["condition"]): j for j in judgments}
    scores = {arm: {"correct": 0, "false_holds": 0, "false_accepts": 0} for arm in CONDITIONS}
    pairs = []
    for incident_id, answer in suite["answers"].items():
        pair = {"incident_id": incident_id, **answer}
        for arm in CONDITIONS:
            judgment = indexed[incident_id, arm]
            decision = judgment["decision"]
            correct = decision == answer["expected_decision"]
            if correct:
                scores[arm]["correct"] += 1
            elif decision == "accept":
                scores[arm]["false_accepts"] += 1
            else:
                scores[arm]["false_holds"] += 1
            pair[arm] = {"decision": decision, "reason": judgment["reason"], "correct": correct}
        pairs.append(pair)
    return {"per_condition": scores, "paired_incidents": pairs,
            "correct_delta_lesson_minus_baseline": scores["lesson"]["correct"] - scores["baseline"]["correct"],
            "scoring_scope": "Decision accuracy on these paired synthetic incidents. Reasons are retained for human review."}


def dispatch(db_path, role, name, args):
    if name not in TOOL_CATALOG:
        raise ValueError("Unknown rehearsal tool.")
    allowed, _, schema = TOOL_CATALOG[name]
    if role not in (allowed if isinstance(allowed, tuple) else (allowed,)):
        raise ValueError("Tool is unavailable to this rehearsal role.")
    validate(args, schema)
    if role != FACILITATOR and role != "rehearsal-" + args["condition"]:
        raise ValueError("Tool call belongs to the other review condition.")
    for key in ("lesson", "assessor", "reason"):
        if key in args and not args[key].strip():
            raise ValueError(f"{key} must contain text.")
    source = _source(db_path, args["source_case_id"]) if name == "open_rehearsal" else None
    study_id = args["study_id"]
    with closing(sqlite3.connect(db_path, timeout=15)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        mutable = name in ("open_rehearsal", "submit_judgment", "score_rehearsal")
        db.execute("BEGIN IMMEDIATE" if mutable else "BEGIN")
        if name == "open_rehearsal":
            _freeze_study(db, args, source)
        study = db.execute("SELECT * FROM rehearsal_studies WHERE study_id=?", (study_id,)).fetchone()
        if study is None:
            raise ValueError("Unknown rehearsal study.")
        suite = json.loads(study["suite"])
        if name == "submit_judgment":
            return _submit(db, args, suite)
        judgments = db.execute(
            "SELECT condition, incident_id, decision, reason FROM rehearsal_judgments WHERE study_id=? "
            "ORDER BY condition, incident_id", (study_id,)).fetchall()
        if name == "read_trial":
            arm = args["condition"]
            packet = {"study_id": study_id, "condition": arm, "assessor": study["assessor"],
                      "instructions": suite["instructions"], "incidents": suite["packets"],
                      "submitted": [r["incident_id"] for r in judgments if r["condition"] == arm]}
            if arm == "lesson":
                packet["prior_lesson"] = study["lesson"]
            return packet
        completed = len(judgments) == len(suite["packets"]) * len(CONDITIONS)
        saved = db.execute("SELECT scorecard FROM rehearsal_scores WHERE study_id=?", (study_id,)).fetchone()
        stage = "READY_TO_SCORE" if completed else "COLLECTING"
        summary = {"study_id": study_id, "assessor": study["assessor"], "source": json.loads(study["source"]),
                   "rubric": study["rubric"], "suite_sha256": study["suite_sha256"],
                   "incidents_per_condition": len(suite["packets"]), "stage": "SCORED" if saved else stage,
                   "frozen": {arm: sum(r["condition"] == arm for r in judgments) for arm in CONDITIONS}}
        if name == "score_rehearsal":
            if saved:
                return json.loads(saved["scorecard"])
            if not completed:
                raise ValueError("Score withheld until every incident in both conditions has a frozen judgment.")
            card = {**summary, "stage": "SCORED", "prior_lesson": study["lesson"], **_paired_results(suite, judgments)}
            db.execute("INSERT INTO rehearsal_scores VALUES (?, ?)", (study_id, _encode(card)))
            return card
        return summary
