"""Replay the offline change-review decision study using recorded observations."""

import json
from pathlib import Path
import re
import sys


def observed_text(value):
    return isinstance(value, str) and value.strip().casefold() not in ("", "unknown")


def observation(record):
    """Return outcome and ordered events separately so missing traces stay unknown."""
    if not isinstance(record, dict):
        return None, None
    outcome = record.get("outcome")
    if not observed_text(outcome):
        outcome = None
    events = record.get("events")
    # Every case in this study exercises an observer. An empty list supplies no trace.
    if record.get("complete") is False or not isinstance(events, list) or not events:
        return outcome, None
    trace = []
    for event in events:
        if not isinstance(event, dict):
            return outcome, None
        phase = event.get("phase")
        actor = event.get("actor")
        digest = event.get("observed_sha256")
        if not (observed_text(phase) and observed_text(actor)):
            return outcome, None
        if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            return outcome, None
        trace.append((phase, actor, digest.lower()))
    return outcome, trace


def compare(case):
    left, before = observation(case.get("reference"))
    right, after = observation(case.get("candidate"))
    if left is None or right is None:
        return "unknown", "unknown", "missing outcome"
    outcome = "equal" if left == right else "different"
    if before is None or after is None:
        return outcome, "unknown", "incomplete event evidence"
    differences = []
    if left != right:
        differences.append(f"{left} -> {right}")
    if len(before) != len(after):
        differences.append(f"{len(before)} -> {len(after)} events")
    for position, (old, new) in enumerate(zip(before, after), start=1):
        if old[:2] != new[:2]:
            differences.append(f"event {position}: {'/'.join(old[:2])} -> {'/'.join(new[:2])}")
            break
        if old[2] != new[2]:
            differences.append(f"event {position}: payload hash changed")
            break
    if differences:
        return outcome, "different", " | ".join(differences)
    return outcome, "equal", "same outcome and ordered event evidence"


def report(data):
    cases = data.get("cases") if isinstance(data, dict) else None
    if not isinstance(cases, list) or not cases:
        raise ValueError("expected a non-empty cases array")
    results = {}
    for case in cases:
        if not isinstance(case, dict) or not observed_text(case.get("case_id")):
            raise ValueError("each case needs a case_id")
        case_id = case["case_id"]
        if case_id in results:
            raise ValueError(f"duplicate case_id {case_id!r}")
        results[case_id] = compare(case)

    width = max(4, max(map(len, results)))
    print("Offline decision study | recorded change-review pairs")
    print(f"{'Case':<{width}}  {'Outcome only':<12}  {'Behavior':<10}  Recorded evidence")
    for case_id, (outcome, behavior, evidence) in results.items():
        print(f"{case_id:<{width}}  {outcome:<12}  {behavior:<10}  {evidence}")

    total = len(results)
    equal_outcomes = sum(outcome == "equal" for outcome, _, _ in results.values())
    equal_behavior = sum(behavior == "equal" for _, behavior, _ in results.values())
    unknown = sum(behavior == "unknown" for _, behavior, _ in results.values())
    missed = sum(
        outcome == "equal" and behavior == "different"
        for outcome, behavior, _ in results.values()
    )
    print(f"\nEqual outcomes: {equal_outcomes}/{total} pairs")
    print(f"Behavioral agreement: {equal_behavior}/{total} pairs ({unknown} unknown)")
    print(f"Divergences missed by outcome only: {missed} of {equal_outcomes} equal-outcome pairs")
    if total - equal_behavior - unknown:
        decision = "HOLD. Recorded behavior diverges."
    elif unknown:
        decision = "HOLD. Complete the missing observations."
    else:
        decision = "ADVANCE TO REVIEW. All recorded behaviors agree."
    print(f"Release recommendation for this fixture: {decision}")


if __name__ == "__main__":
    try:
        path = Path(__file__).with_name("observations.json")
        report(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        sys.exit(f"Study input error: {error}")
