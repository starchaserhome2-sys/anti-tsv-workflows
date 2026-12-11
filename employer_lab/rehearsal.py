"""Run a paired TestOps rehearsal over MCP with inspectable, deterministic reviewers."""

import json

from .review_rules import review_global_barrier, review_per_change, review_reported_outcomes
from .runner import LabToolError


SOURCE = "rollout-repair"
STUDY = "rollout-transfer"
LESSON = ("Compare the ordered callbacks and versions within each change, including rollback "
          "after a failed commit. Independent changes may overlap.")


class EditableScoreSheet:
    """The old process grades entered cells immediately and lets a reviewer replace them."""

    def __init__(self, answers):
        self.answers = answers
        self.cells = {}

    def submit(self, incident, decision):
        self.cells[incident] = decision

    def grade(self):
        return {"correct": sum(self.answers[key] == value for key, value in self.cells.items()),
                "entered": len(self.cells)}


def _refusal(lab, expected, role, tool, **args):
    try:
        lab.call(role, tool, **args)
    except LabToolError as error:
        if expected not in str(error):
            raise RuntimeError(f"{tool} failed for an unexpected reason: {error}") from error
        return str(error)
    raise RuntimeError(f"{role} unexpectedly succeeded at {tool}")


def _sheet_replay(card):
    """Replay the baseline decisions against a permissive sheet after actual scoring."""
    rows = card["paired_incidents"]
    sheet = EditableScoreSheet({r["incident_id"]: r["expected_decision"] for r in rows})
    first = rows[0]
    sheet.submit(first["incident_id"], first["baseline"]["decision"])
    early = sheet.grade()
    for row in rows[1:]:
        sheet.submit(row["incident_id"], row["baseline"]["decision"])
    submitted = sheet.grade()
    for incident, leaked_answer in sheet.answers.items():
        sheet.submit(incident, leaked_answer)
    return {"after_one_entry": early, "as_submitted": submitted, "after_reading_key": sheet.grade()}


def run(lab):
    query = {"study_id": STUDY}
    started = lab.call("rehearsal", "open_rehearsal", **query, source_case_id=SOURCE,
                       lesson=LESSON, assessor="Two scripted policies: final-status dashboard and per-change audit.")
    baseline = lab.call("rehearsal-baseline", "read_trial", **query, condition="baseline")
    lesson = lab.call("rehearsal-lesson", "read_trial", **query, condition="lesson")
    if (started["source"]["case_id"] != SOURCE or baseline["incidents"] != lesson["incidents"]
            or "prior_lesson" in baseline or lesson["prior_lesson"] != LESSON):
        raise RuntimeError("The source case, common incident packets or treatment assignment changed.")
    refused = {
        "read_other_arm": _refusal(lab, "other review condition", "rehearsal-baseline", "read_trial",
                                   **query, condition="lesson"),
        "view_scorer": _refusal(lab, "Unknown tool for this role", "rehearsal-baseline",
                                "score_rehearsal", **query),
    }
    submissions = {}
    for condition, packet, reviewer in [("baseline", baseline, review_reported_outcomes),
                                        ("lesson", lesson, review_per_change)]:
        role = f"rehearsal-{condition}"
        for incident in packet["incidents"]:
            decision, reason = reviewer(incident)
            args = {**query, "condition": condition, "incident_id": incident["incident_id"],
                    "decision": decision, "reason": reason}
            if len(submissions) == 9:
                refused["early_score"] = _refusal(lab, "withheld", "rehearsal", "score_rehearsal", **query)
            frozen = lab.call(role, "submit_judgment", **args)
            if frozen["frozen"] is not True or "correct" in frozen:
                raise RuntimeError("A submitted judgment must be frozen without correctness feedback.")
            submissions[condition, incident["incident_id"]] = args

    card = lab.call("rehearsal", "score_rehearsal", **query)
    expected = {"baseline": {"correct": 2, "false_accepts": 3, "false_holds": 0},
                "lesson": {"correct": 5, "false_accepts": 0, "false_holds": 0}}
    if card["per_condition"] != expected or card["source"] != started["source"]:
        raise RuntimeError("The independent MCP scorer disagrees with the release-review regression.")
    by_id = {r["incident_id"]: r for r in card["paired_incidents"]}
    if {key for key, row in by_id.items() if not row["baseline"]["correct"]} != {"h17", "h46", "h85"}:
        raise RuntimeError("Expected the dashboard to miss the early commit, stale version and missing rollback.")
    for key, problem in [("h17", "A change commits before its last validation"),
                         ("h46", "The adapter reports success with a stale payload"),
                         ("h85", "A rejected change leaves a partially updated observer")]:
        row = by_id[key]
        lab.record(problem, row["baseline"]["reason"], row["lesson"]["reason"],
                   {"incident": key, "expected": row["expected_decision"], "baseline": row["baseline"]["decision"],
                    "reviewed": row["lesson"]["decision"], "scorer_observation": row["evidence"]})

    overlap = next(p for p in lesson["incidents"] if p["incident_id"] == "h28")
    global_decision, global_reason = review_global_barrier(overlap)
    aligned = by_id["h28"]["lesson"]
    if (global_decision != "hold" or by_id["h28"]["expected_decision"] != "accept"
            or not aligned["correct"] or by_id["h63"]["expected_decision"] != "accept"):
        raise RuntimeError("The legal overlap and healthy single-change controls must qualify.")
    lab.record("A global validation rule blocks independent changes", global_reason, aligned["reason"],
               {"incident": "h28", "global_rule": global_decision, "per_change": aligned["decision"],
                "independent_changes": by_id["h28"]["evidence"]["matching_changes"],
                "healthy_control": {"incident": "h63", "verdict": by_id["h63"]["expected_decision"]}})

    original = submissions["baseline", "h17"]
    amended = {**original, "decision": "hold", "reason": "Changed after seeing the key."}
    refused["rewrite_after_scoring"] = _refusal(lab, "frozen", "rehearsal-baseline", "submit_judgment",
                                                **amended)
    # Replaying the original response must leave all ten frozen decisions intact.
    retry = lab.call("rehearsal", "submit_judgment", **original)
    finished_arm = lab.call("rehearsal", "read_trial", **query, condition="baseline")
    final = lab.call("rehearsal", "read_rehearsal", **query)
    if (not retry["frozen"] or set(finished_arm["submitted"]) != set(by_id)
            or final["stage"] != "SCORED" or final["frozen"] != {"baseline": 5, "lesson": 5}
            or lab.call("rehearsal", "score_rehearsal", **query) != card):
        raise RuntimeError("The recovered scorecard or frozen responses changed after a retry.")
    sheet = _sheet_replay(card)
    if sheet["as_submitted"]["correct"] != 2 or sheet["after_reading_key"]["correct"] != 5:
        raise RuntimeError("The editable score sheet did not reproduce the grading defect.")
    lab.record("A reviewer sees the answer key and revises an already graded response",
               "The editable sheet grades its first entry and lets the baseline rewrite 2/5 to 5/5.",
               "MCP withholds the score at 9/10 judgments, isolates the arms and retains the original 2/5.",
               {"sheet": sheet, "MCP_refusals": refused, "scripted_scores": card["per_condition"],
                "source_case": SOURCE, "source_revision": started["source"]["revision"], "study_id": STUDY,
                "scorecard_file": "rehearsal-scorecard.json"})
    (lab.directory / "rehearsal-scorecard.json").write_text(
        json.dumps({"experiment": "scripted review policy comparison", "incident_packets": baseline["incidents"],
                    "scorecard": card}, indent=2) + "\n", encoding="utf-8")
