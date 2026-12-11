"""Execute the TSV pilot's independent checks and capture first trace differences."""

from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))


def compare_trace(pair):
    expected = pair["reference"]
    observed = pair["candidate"]
    differences = {}
    if expected["outcome"] != observed["outcome"]:
        differences["outcome"] = {"expected": expected["outcome"], "observed": observed["outcome"]}
    left = expected["events"]
    right = observed["events"]
    for index in range(max(len(left), len(right))):
        before = left[index] if index < len(left) else None
        after = right[index] if index < len(right) else None
        if before != after:
            differences["first_event"] = {"index": index, "expected": before, "observed": after}
            break
    return {"case": pair["case_id"], "passed": not differences, "differences": differences}


def run():
    from acceptance import ConfigParityAcceptance
    from capture_contract_traces import capture_contract_traces

    checks = []
    for name in unittest.defaultTestLoader.getTestCaseNames(ConfigParityAcceptance):
        result = unittest.TestResult()
        ConfigParityAcceptance(name).run(result)
        failures = result.failures + result.errors
        check = {"name": name, "passed": result.wasSuccessful() and not result.skipped}
        if failures:
            check["detail"] = failures[0][1].strip().splitlines()[-1][:400]
        checks.append(check)
    traces = [compare_trace(pair) for pair in capture_contract_traces()["cases"]]
    return {"checks": checks, "traces": traces}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        report = run()
    Path("receipt.json").write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
