"""Three executable release-review policies for the same incident packet.

An assessor receives requests, events and reported outcomes. The MCP scorer's
answer key and incident IDs play no part in these policies.
"""


def review_reported_outcomes(packet):
    """A team's old dashboard checks only whether each change got its expected status."""
    expected = {r["change"]: "rejected" if r["commit_failure"] else "applied"
                for r in packet["requests"]}
    if packet["outcomes"] != expected:
        return "hold", f"Expected final statuses {expected}, observed {packet['outcomes']}."
    return "accept", f"The adapter reported the expected final statuses {expected}."


def review_global_barrier(packet):
    """A first attempt at applying the previous incident's lesson across all changes."""
    first_commit = None
    for event in packet["events"]:
        if event["phase"] == "commit" and first_commit is None:
            first_commit = event
        if event["phase"] == "validate" and first_commit is not None:
            return "hold", (f"{first_commit['observer']} committed change {first_commit['change']} "
                            f"before {event['observer']} validated change {event['change']}.")
    return review_reported_outcomes(packet)


def next_observer(order, completed):
    return order[len(completed)] if len(completed) < len(order) else None


def review_change(request, events):
    """Return the first broken invariant while following a single transaction."""
    order = request["observers"]
    validated, committed, compensated = [], [], []
    failed = None
    for event in events:
        phase, observer = event["phase"], event["observer"]
        version = request["prior"] if phase == "rollback" else request["proposed"]
        if event["version"] != version:
            return f"{observer} saw {event['version']} during {phase}, expected {version}."
        if phase == "validate":
            if event["result"] != "ok" or observer != next_observer(order, validated):
                return f"Unexpected validation from {observer} after votes {validated}."
            validated.append(observer)
        elif phase == "commit":
            if validated != order:
                return f"{observer} committed while {order[len(validated)]} had yet to validate."
            if failed or observer != next_observer(order, committed):
                return f"Unexpected commit by {observer} after successful commits {committed}."
            expected_result = "error" if observer == request["commit_failure"] else "ok"
            if event["result"] != expected_result:
                return f"{observer}'s commit returned {event['result']}, expected {expected_result}."
            if event["result"] == "error":
                failed = observer
            else:
                committed.append(observer)
        elif phase == "rollback":
            if (not failed or event["result"] != "ok"
                    or observer != next_observer(committed, compensated)):
                return f"Unexpected compensation of {observer} after successful commits {committed}."
            compensated.append(observer)
        else:
            return f"Unknown callback {phase} from {observer}."
    if failed and compensated != committed:
        return f"After {failed} failed, {', '.join(committed[len(compensated):])} still needed rollback."
    if validated != order or failed != request["commit_failure"] or (not failed and committed != order):
        return f"Incomplete callbacks: votes {validated}, successful commits {committed}, failure {failed}."
    return None


def review_per_change(packet):
    """Check the dashboard, then inspect callback order, payload and compensation per change."""
    decision, reason = review_reported_outcomes(packet)
    if decision == "hold":
        return decision, reason
    requests = {r["change"]: r for r in packet["requests"]}
    by_change = {key: [] for key in requests}
    for event in packet["events"]:
        if event["change"] not in by_change:
            return "hold", f"A callback cites unregistered change {event['change']}."
        by_change[event["change"]].append(event)
    for key, request in requests.items():
        issue = review_change(request, by_change[key])
        if issue:
            return "hold", f"Change {key}: {issue}"
    return "accept", f"Callbacks, versions and final statuses match for {', '.join(requests)}."
