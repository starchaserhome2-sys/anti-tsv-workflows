"""Independent TestOps qualification of a single TSV fake_config.py candidate."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory


FIXTURE = Path(__file__).parent / "fixtures" / "config_parity"
SUITE_FILES = (
    "run_suite.py", "acceptance.py", "capture_contract_traces.py",
    "reference_config.py", "config_contract.py",
)
EXAMPLES = {"seed": "fake_config.py", "repair": "repair.py"}
CHECKS = {
    "test_fake_has_no_direct_reference_import",
    "test_all_validators_accept_before_commit_and_publication",
    "test_false_vote_and_ordinary_validator_exception_abort_without_commits",
    "test_existing_tsv_validation_error_propagates_without_commit",
    "test_later_commit_fault_compensates_only_prior_successful_commits",
    "test_rollback_fault_does_not_block_other_compensation_or_fresh_retry",
    "test_staged_and_callback_payloads_are_deeply_isolated",
}
SCENARIOS = {
    "accepted-two", "reject-first", "commit-fault-one",
    "commit-fault-after-write", "isolated-validation", "single-success",
}
RECEIPTS = """CREATE TABLE IF NOT EXISTS config_parity_receipts (
    candidate_sha256 TEXT NOT NULL,
    verifier_sha256 TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY (candidate_sha256, verifier_sha256)
)"""


def builtin_candidates():
    return {key: sha256((FIXTURE / filename).read_bytes()).hexdigest()
            for key, filename in EXAMPLES.items()}


def suite_identity():
    """Pin every check, oracle, trace driver and receipt interpreter."""
    files = [FIXTURE / name for name in SUITE_FILES] + [Path(__file__)]
    manifest = {path.name: sha256(path.read_bytes()).hexdigest() for path in files}
    return sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()


def _unresolved(candidate_sha256, reason):
    return {
        "candidate_sha256": candidate_sha256, "verifier_sha256": suite_identity(),
        "outcome": "UNRESOLVED", "passed": False, "checks": [], "traces": [], "reason": reason,
    }


def _complete(items, field, expected):
    return (isinstance(items, list) and len(items) == len(expected)
            and all(isinstance(item, dict) and type(item.get("passed")) is bool
                    and isinstance(item.get(field), str) for item in items)
            and {item[field] for item in items} == expected)


def _interpret(candidate_sha256, data):
    if not isinstance(data, dict) or not _complete(data.get("checks"), "name", CHECKS):
        return _unresolved(candidate_sha256, "The runner did not return all seven acceptance checks.")
    if not _complete(data.get("traces"), "case", SCENARIOS):
        return _unresolved(candidate_sha256, "The runner did not return all six trace comparisons.")
    passed = all(row["passed"] for row in data["checks"] + data["traces"])
    return {
        "candidate_sha256": candidate_sha256, "verifier_sha256": suite_identity(),
        "outcome": "PASS" if passed else "FAIL", "passed": passed,
        "checks": data["checks"], "traces": data["traces"],
    }


def _evaluate(source):
    """Run only on code trusted to execute with this account's OS permissions."""
    candidate_sha256 = sha256(source).hexdigest()
    with TemporaryDirectory(prefix="tsv-qualification-") as tmp:
        run_dir = Path(tmp)
        for name in SUITE_FILES:
            (run_dir / name).write_bytes((FIXTURE / name).read_bytes())
        (run_dir / "fake_config.py").write_bytes(source)
        try:
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "run_suite.py"], cwd=tmp,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=20, check=False,
            )
        except subprocess.TimeoutExpired:
            return _unresolved(candidate_sha256, "The independent verifier exceeded 20 seconds.")
        receipt = run_dir / "receipt.json"
        if completed.returncode or not receipt.is_file():
            return _unresolved(candidate_sha256, f"Verifier exited {completed.returncode} without a complete receipt.")
        try:
            data = json.loads(receipt.read_text(encoding="utf-8"))
        except (UnicodeError, ValueError):
            return _unresolved(candidate_sha256, "The independent verifier returned unreadable results.")
        return _interpret(candidate_sha256, data)


def verify(db, candidate_sha256):
    """Run a bundled specimen or read evidence from the trusted local TestOps CLI."""
    for name, filename in EXAMPLES.items():
        source = (FIXTURE / filename).read_bytes()
        if sha256(source).hexdigest() == candidate_sha256:
            return {**_evaluate(source), "origin": f"bundled-{name}"}
    db.execute(RECEIPTS)
    row = db.execute(
        "SELECT receipt FROM config_parity_receipts WHERE candidate_sha256 = ? AND verifier_sha256 = ?",
        (candidate_sha256, suite_identity()),
    ).fetchone()
    if row is None:
        return _unresolved(candidate_sha256, "TestOps must run the local verifier on this candidate with this suite.")
    try:
        stored = json.loads(row[0])
    except (TypeError, ValueError):
        return _unresolved(candidate_sha256, "The stored TestOps receipt is unreadable.")
    if (not isinstance(stored, dict) or stored.get("candidate_sha256") != candidate_sha256
            or stored.get("verifier_sha256") != suite_identity()):
        return _unresolved(candidate_sha256, "The stored TestOps receipt belongs to different bytes or a different suite.")
    result = _interpret(candidate_sha256, stored)
    return {**result, "origin": "local-testops-runner"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=(
        "Run the independent TSV pilot on a local fake_config.py you trust to execute. "
        "The subprocess inherits your account's permissions. Record its result for MCP TestOps."
    ))
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    args = parser.parse_args(argv)
    result = _evaluate(args.candidate.read_bytes())
    if result["outcome"] != "UNRESOLVED":
        with closing(sqlite3.connect(args.db, timeout=15)) as db, db:
            db.execute(RECEIPTS)
            db.execute(
                "INSERT OR REPLACE INTO config_parity_receipts VALUES (?, ?, ?)",
                (result["candidate_sha256"], result["verifier_sha256"], json.dumps(result)),
            )
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else (2 if result["outcome"] == "UNRESOLVED" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
