"""Replay the TSV configuration repair through five employees and fresh MCP processes."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


PROTOCOL = "2026-07-28"


def tool_call(database, role, name, arguments):
    """Each invocation is a new client connection and a new server process."""
    request = {
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": PROTOCOL,
                "io.modelcontextprotocol/clientCapabilities": {},
                "io.modelcontextprotocol/clientInfo": {"name": "anti-tsv-demo", "version": "0.1.0"},
            },
            "name": name, "arguments": arguments,
        },
    }
    run = subprocess.run(
        [sys.executable, "-B", "-m", "anti_tsv.server", "--db", str(database), "--role", role],
        input=(json.dumps(request) + "\n").encode("utf-8"),
        capture_output=True, timeout=60, check=True,
    )
    message = json.loads(run.stdout)
    if "error" in message:
        raise RuntimeError(f"{name}: {message['error']}")
    result = message["result"]
    if result.get("isError"):
        raise RuntimeError(f"{name}: {result['content']}")
    return result["structuredContent"]


def perform(database, case_id, *, call=tool_call, client="anti-tsv-demo", protocol=PROTOCOL):
    opened = call(database, "liaison", "open_change", {
        "case_id": case_id, "operation_id": "commission", "requirement": "config-observer-parity-v1"})
    if (opened["status"], opened["next_owner"], opened["revision"]) != ("OPEN", "developer", 1):
        raise RuntimeError("The liaison did not issue the expected work order")
    examples = opened["examples"]
    steps = [
        ("developer", "submit_candidate", {"candidate_sha256": examples["seed"]}, "SUBMITTED"),
        ("testops", "verify_candidate", {}, "FAILED"),
        ("reviewer", "review_candidate", {"recommendation": "return",
         "rationale": "Observer 1 commits before observer 2 validates. The accepted-two trace diverges."}, "REVIEWED"),
        ("owner", "record_disposition", {"decision": "return"}, "RETURNED"),
        ("developer", "submit_candidate", {"candidate_sha256": examples["repair"]}, "SUBMITTED"),
        ("testops", "verify_candidate", {}, "VERIFIED"),
        ("reviewer", "review_candidate", {"recommendation": "accept",
         "rationale": "The repaired fake passes the acceptance suite and matches every reference trace."}, "REVIEWED"),
        ("owner", "record_disposition", {"decision": "accept"}, "ACCEPTED"),
    ]
    timeline = [{"revision": 1, "role": "liaison", "tool": "open_change",
                 "status": "OPEN", "next_owner": "developer"}]
    for revision, (role, tool, payload, expected_status) in enumerate(steps, start=2):
        if timeline[-1]["next_owner"] != role:
            raise RuntimeError("The previous handoff named a different recipient")
        args = {"case_id": case_id, "operation_id": f"step-{revision}",
                "expected_revision": revision - 1, **payload}
        dossier = call(database, role, tool, args)
        if (dossier["revision"], dossier["status"]) != (revision, expected_status):
            raise RuntimeError(f"Unexpected outcome at revision {revision}")
        event = {"revision": revision, "role": role, "tool": tool, "status": expected_status,
                 "next_owner": dossier["next_owner"]}
        if tool == "verify_candidate":
            verification = dossier["verification"]
            checks = verification["checks"]
            traces = verification["traces"]
            passed = (sum(c["passed"] for c in checks), sum(t["passed"] for t in traces))
            if len(checks) != 7 or len(traces) != 6 or passed != ((1, 1) if expected_status == "FAILED" else (7, 6)):
                raise RuntimeError("The independent verifier produced unexpected evidence")
            event.update(acceptance_passed=passed[0], trace_matches=passed[1],
                         divergent=[t["case"] for t in traces if not t["passed"]],
                         candidate_sha256=dossier["candidate_sha256"],
                         verifier_sha256=verification["verifier_sha256"])
        timeline.append(event)
    resumed = call(database, "developer", "read_change", {"case_id": case_id})
    if resumed != dossier or len(resumed["history"]) != len(timeline):
        raise RuntimeError("The fresh process could not reproduce the accepted dossier")
    encoded = json.dumps(resumed, sort_keys=True, separators=(",", ":")).encode()
    return {
        "case_id": case_id, "protocol": protocol, "client": client,
        "timeline": timeline, "fresh_session_status": resumed["status"],
        "fresh_session_revision": resumed["revision"],
        "dossier_sha256": hashlib.sha256(encoded).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Retain the workflow in this SQLite file")
    parser.add_argument("--case-id", default="observer-repair")
    parser.add_argument("--json", action="store_true", help="Print the machine-readable run record")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        database = options.db.resolve() if options.db else Path(temporary) / "demo.sqlite"
        report = perform(database, options.case_id)
    if options.json:
        print(json.dumps(report, indent=2))
        return
    for row in report["timeline"]:
        print(f"{row['revision']}  {row['role']:<10}  {row['tool']:<20}  {row['status']}")
        if "acceptance_passed" in row:
            print(f"   {row['acceptance_passed']}/7 acceptance checks, {row['trace_matches']}/6 matching traces")
    print(f"Fresh process read revision {report['fresh_session_revision']}: "
          f"{report['fresh_session_status']}")


if __name__ == "__main__":
    main()
