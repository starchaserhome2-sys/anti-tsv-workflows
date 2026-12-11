"""Build five calendar review packets from a pinned, local Dots module.

The report in each packet comes from an actual API call. The scoring key uses
independently specified calendar facts. Only the facilitator receives the key.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import sys
from types import ModuleType
from uuid import uuid4

from .profile import EXPECTED_FILES, SOURCE


INSTRUCTIONS = (
    "Review the reported calendar coverage verdict for the supplied request. "
    "Choose accept if it follows from the calendar and observed starts, or hold "
    "if it conflicts with them. Give the evidence behind your decision. All times "
    "are UTC minutes from the specified origin. The half-open request and session "
    "ranges include their start and exclude their end. Only full bars aligned to "
    "the anchor and contained in an OPEN session and the request are expected. "
    "CLOSED and DISABLED sessions require no bars. COMPLETE means all expected "
    "bars are present, GAP/INCOMPLETE means a known expected bar is missing, "
    "UNKNOWN means the calendar is absent, and INDETERMINATE means supplied "
    "session facts leave part of the request unresolved or contradictory."
)


@dataclass(frozen=True)
class Incident:
    incident_id: str
    origin_utc: str
    end_minute: int
    interval_minutes: int
    periods: tuple | None
    observed: tuple
    # The expected verdict and the facts below were derived from the request by hand.
    expected: str
    reason: str
    report_path: str = "original"


CASES = (
    Incident("m41", "2026-08-04T09:00:00+00:00", 12, 2,
             ((0, 4, "OPEN"), (4, 8, "DISABLED"), (8, 12, "OPEN")),
             (10, 0, 2, 8, 8), "COMPLETE",
             "Open starts 0, 2, 8 and 10 are present. The disabled interval requires none."),
    Incident("p17", "2026-08-05T13:00:00+00:00", 12, 2,
             ((0, 6, "OPEN"), (6, 8, "CLOSED"), (8, 12, "OPEN")),
             (0, 4, 6, 10), "GAP/INCOMPLETE",
             "Starts 2 and 8 are absent in separate open sessions. The observation at 6 is outside both.",
             "gap-branch-control"),
    Incident("r82", "2026-08-06T18:00:00+00:00", 9, 3, None,
             (0, 3, 6), "UNKNOWN",
             "Three aligned observations cannot establish which sessions were open without a calendar."),
    Incident("k26", "2026-08-10T04:00:00+00:00", 9, 3, ((0, 12, "OPEN"),),
             (6, 3, 0), "COMPLETE",
             "Full bars starting at 0, 3 and 6 cover the request. The start at 9 is outside its half-open end.",
             "extended-request-control"),
    Incident("c53", "2026-08-11T15:00:00+00:00", 12, 3,
             ((0, 9, "OPEN"), (6, 12, "CLOSED")), (0, 3, 6), "INDETERMINATE",
             "The interval from 6 to 9 is asserted to be both open and closed. Observations cannot settle that conflict."),
)


@contextmanager
def _calendar_module(source: bytes):
    # Separate registrations keep concurrent studies and dataclass annotations isolated.
    name = "dots_calendar_rehearsal_" + uuid4().hex
    module = ModuleType(name)
    sys.modules[name] = module
    try:
        exec(compile(source, "<pinned-dots-calendar>", "exec"), module.__dict__)
        yield module
    finally:
        sys.modules.pop(name, None)


def _run_incident(incident, api):
    origin = datetime.fromisoformat(incident.origin_utc)
    minute = timedelta(minutes=1)

    def instant(offset):
        return origin + offset * minute

    calendar = None
    if incident.periods is not None:
        periods = tuple(api.SessionPeriod(instant(a), instant(b), api.SessionState(state))
                        for a, b, state in incident.periods)
        calendar = api.SessionCalendar("review-calendar", "v1", "SIM", "UTC",
                                       instant(0), instant(60), instant(0), instant(60), periods)
    actual_end = incident.end_minute
    if incident.report_path == "extended-request-control":
        # Integration fault: the caller asks for one extra bar, but labels the report with its original window.
        actual_end += incident.interval_minutes
    result = api.assess_calendar_coverage(
        calendar, canonical_symbol="SIM", range_start_utc=origin, range_end_utc=instant(actual_end),
        bar_interval=incident.interval_minutes * minute, alignment_anchor_utc=origin,
        observed_bar_starts_utc=tuple(instant(i) for i in incident.observed),
        evaluation_time_utc=instant(30), mode=api.CalendarMode.REPLAY,
    )
    return {
        "incident_id": incident.incident_id, "origin_utc": origin.astimezone(timezone.utc).isoformat(),
        "request_minutes": [0, incident.end_minute], "bar_interval_minutes": incident.interval_minutes,
        "alignment_anchor_minute": 0,
        "calendar_periods": None if incident.periods is None else [
            {"start_minute": a, "end_minute": b, "state": state} for a, b, state in incident.periods
        ],
        "observed_start_minutes": list(incident.observed), "reported_verdict": result.state.value,
    }


def rehearsal_suite(root: Path):
    """Generate blind packets and the facilitator's separate decision key."""
    original = (root / SOURCE).read_bytes()
    if sha256(original).hexdigest() != EXPECTED_FILES[SOURCE]:
        raise ValueError("Calendar source differs from the pinned report profile.")
    line_end = b"\r\n" if b"\r\n" in original else b"\n"
    branch = b"elif gaps:" + line_end + b"        state = CoverageState.GAP_INCOMPLETE"
    if original.count(branch) != 1:
        raise ValueError("Expected one gap disposition in the pinned calendar source.")
    negative_control = original.replace(branch, branch.replace(b"GAP_INCOMPLETE", b"COMPLETE"))
    packets = []
    answers = {}
    with _calendar_module(original) as candidate, _calendar_module(negative_control) as control:
        for incident in CASES:
            api = control if incident.report_path == "gap-branch-control" else candidate
            packet = _run_incident(incident, api)
            packets.append(packet)
            answers[incident.incident_id] = {
                "expected_decision": "accept" if packet["reported_verdict"] == incident.expected else "hold",
                "evidence": {"expected_verdict": incident.expected, "reason": incident.reason},
            }
    return {"instructions": INSTRUCTIONS, "rubric": "dots-calendar-coverage-v1",
            "packets": packets, "answers": answers}
