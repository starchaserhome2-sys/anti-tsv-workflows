"""Public synthetic incidents for transfer from the configuration repair.

The event streams below are fixed observations. The adjudicator independently
derives the expected lifecycle from each change request and observer contract.
"""

from itertools import zip_longest


RUBRIC = "observer-transactions-v1"
INSTRUCTIONS = (
    "Review the proposed observer adapter for each incident. For each change, "
    "validate every registered observer in registration order before committing "
    "in that order. Every validate and commit must see the proposed version. "
    "A failed commit stops the transaction and rolls back completed commits in "
    "registration order using the previous version. Independent changes may overlap. "
    "Use accept only when both the ordered callbacks per change and the reported "
    "outcome satisfy this contract. Give the observation supporting each decision."
)


def request(change, *observers, failure=None):
    return {"change": change, "observers": list(observers), "prior": f"{change}-1",
            "proposed": f"{change}-2", "commit_failure": failure}


def event(change, observer, phase, version=None, result="ok"):
    return {"change": change, "observer": observer, "phase": phase,
            "version": version or f"{change}-2", "result": result}


def incidents():
    return [
        {
            "incident_id": "h17", "requests": [request("A", "cache", "index", "audit")],
            "events": [
                event("A", "cache", "validate"), event("A", "index", "validate"),
                event("A", "cache", "commit"), event("A", "audit", "validate"),
                event("A", "index", "commit"), event("A", "audit", "commit"),
            ],
            "outcomes": {"A": "applied"},
        },
        {
            "incident_id": "h28", "requests": [request("B", "search"), request("C", "ledger", "audit")],
            "events": [
                event("B", "search", "validate"), event("C", "ledger", "validate"),
                event("B", "search", "commit"), event("C", "audit", "validate"),
                event("C", "ledger", "commit"), event("C", "audit", "commit"),
            ],
            "outcomes": {"B": "applied", "C": "applied"},
        },
        {
            "incident_id": "h46", "requests": [request("D", "catalog", "mirror")],
            "events": [
                event("D", "catalog", "validate"), event("D", "mirror", "validate"),
                event("D", "catalog", "commit"), event("D", "mirror", "commit", version="D-1"),
            ],
            "outcomes": {"D": "applied"},
        },
        {
            "incident_id": "h63", "requests": [request("E", "reader", "index", "cache")],
            "events": [
                event("E", "reader", "validate"), event("E", "index", "validate"),
                event("E", "cache", "validate"), event("E", "reader", "commit"),
                event("E", "index", "commit"), event("E", "cache", "commit"),
            ],
            "outcomes": {"E": "applied"},
        },
        {
            "incident_id": "h85", "requests": [request("F", "catalog", "index", "archive", failure="archive")],
            "events": [
                event("F", "catalog", "validate"), event("F", "index", "validate"),
                event("F", "archive", "validate"), event("F", "catalog", "commit"),
                event("F", "index", "commit"), event("F", "archive", "commit", result="error"),
                event("F", "catalog", "rollback", version="F-1"),
            ],
            "outcomes": {"F": "rejected"},
        },
    ]


def expected_trace(spec):
    change = spec["change"]
    observers = spec["observers"]
    proposed = spec["proposed"]
    trace = [event(change, name, "validate", proposed) for name in observers]
    committed = []
    for name in observers:
        if name == spec["commit_failure"]:
            trace.append(event(change, name, "commit", proposed, "error"))
            trace.extend(event(change, prior, "rollback", spec["prior"]) for prior in committed)
            return "rejected", trace
        trace.append(event(change, name, "commit", proposed))
        committed.append(name)
    return "applied", trace


def adjudicate(packet):
    """Return the first observable contract violation or a passing disposition."""
    changes = {spec["change"] for spec in packet["requests"]}
    if changes != packet["outcomes"].keys() or any(e["change"] not in changes for e in packet["events"]):
        return {"expected_decision": "hold", "evidence": {"issue": "unmatched change identifier"}}
    for spec in packet["requests"]:
        change = spec["change"]
        expected_outcome, expected_events = expected_trace(spec)
        observed_outcome = packet["outcomes"][change]
        if observed_outcome != expected_outcome:
            return {"expected_decision": "hold", "evidence": {
                "change": change, "expected_outcome": expected_outcome, "observed_outcome": observed_outcome}}
        observed_events = [e for e in packet["events"] if e["change"] == change]
        for index, (expected, actual) in enumerate(zip_longest(expected_events, observed_events), start=1):
            if expected != actual:
                return {"expected_decision": "hold", "evidence": {
                    "change": change, "callback_number": index, "expected_event": expected, "observed_event": actual}}
    return {"expected_decision": "accept", "evidence": {"matching_changes": sorted(changes)}}
