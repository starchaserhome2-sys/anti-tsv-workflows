"""Emit ordered callbacks for the reference service and seeded double."""

import hashlib
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from fake_config import FakeHierarchicalConfigService
from reference_config import HierarchicalConfigService


_SCENARIOS = (
    ("accepted-two", ("accept", "accept")),
    ("reject-first", ("reject", "accept")),
    ("commit-fault-one", ("commit-fault",)),
    ("commit-fault-after-write", ("accept", "commit-fault")),
    ("isolated-validation", ("mutate-validation",)),
    ("single-success", ("accept",)),
)


class TraceObserver:
    def __init__(self, actor: str, behavior: str, events: list[dict[str, str]]) -> None:
        self.actor = actor
        self.behavior = behavior
        self.events = events

    def _observe(self, phase: str, configuration: dict) -> None:
        encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.events.append({
            "phase": phase,
            "actor": self.actor,
            "observed_sha256": hashlib.sha256(encoded).hexdigest(),
        })

    def validate_configuration_update(self, proposed_config: dict) -> bool:
        self._observe("validate", proposed_config)
        if self.behavior == "mutate-validation":
            proposed_config["retry"]["delay"] = 99
        return self.behavior != "reject"

    def commit_configuration_update(self, proposed_config: dict) -> None:
        self._observe("commit", proposed_config)
        if self.behavior == "commit-fault":
            raise RuntimeError("Recorded scenario commit fault")

    def rollback_configuration_update(self, previous_config: dict) -> None:
        self._observe("rollback", previous_config)


def _run(service_type, behaviors: tuple[str, ...]) -> dict:
    service = service_type({"release": "stable", "retry": {"delay": 2}})
    service.stage_config({"release": "candidate", "retry": {"delay": 5}})
    events: list[dict[str, str]] = []
    for index, behavior in enumerate(behaviors, start=1):
        service.register_observer(TraceObserver(f"observer-{index}", behavior, events))
    outcome = "returned"
    try:
        service.resolve_config()
    except Exception as error:
        outcome = type(error).__name__
    return {"outcome": outcome, "events": events}


def capture_contract_traces() -> dict:
    return {
        "cases": [
            {
                "case_id": case_id,
                "reference": _run(HierarchicalConfigService, behaviors),
                "candidate": _run(FakeHierarchicalConfigService, behaviors),
            }
            for case_id, behaviors in _SCENARIOS
        ],
    }


if __name__ == "__main__":
    output = json.dumps(capture_contract_traces(), indent=2) + "\n"
    sys.stdout.buffer.write(output.encode("utf-8"))
