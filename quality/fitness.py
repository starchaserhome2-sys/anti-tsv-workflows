"""Executable portfolio fitness functions. Run from any directory with Python 3.10+."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "anti_tsv"
FIXTURE = PACKAGE / "fixtures" / "config_parity"
SKILLS = {
    "tsv-engineering-handoff": {"open_change", "submit_candidate"},
    "tsv-repair-qualification": {"verify_candidate", "review_candidate", "record_disposition"},
    "tsv-incident-rehearsal": {"open_rehearsal", "read_trial", "submit_judgment", "score_rehearsal"},
}


def imports(source):
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update(f"{node.module or ''}.{alias.name}".strip(".") for alias in node.names)
    return names


def boundary_errors(directory):
    errors = []
    local = {p.stem for p in directory.glob("*.py")} | {"anti_tsv"}
    for path in sorted(directory.glob("*.py")):
        names = imports(path.read_text(encoding="utf-8"))
        for name in sorted(names):
            root = name.split(".")[0]
            if root not in sys.stdlib_module_names and root not in local:
                errors.append(f"{path.name} imports an external runtime: {name}")
            if path.stem not in {"server", "demo", "hooks"}:
                relative = name.removeprefix("anti_tsv.").split(".")[0]
                if relative in {"server", "demo", "hooks"}:
                    errors.append(f"{path.name} depends on a host entry point: {name}")
    return errors


def boundaries():
    errors = boundary_errors(PACKAGE)
    if errors:
        raise ValueError("; ".join(errors))
    return {"checked_modules": len(list(PACKAGE.glob("*.py")))}


def trace_provenance():
    archived = (ROOT / "cases/change-review/observations.json").read_bytes()
    run = subprocess.run([sys.executable, "-B", "capture_contract_traces.py"], cwd=FIXTURE,
                         capture_output=True, check=True, timeout=30)
    if json.loads(archived) != json.loads(run.stdout):
        raise ValueError("The packaged reference and seed no longer reproduce the archived callback traces")
    return {"cases": len(json.loads(archived)["cases"]), "archive_sha256": hashlib.sha256(archived).hexdigest()}


def wire(role, requests, db):
    frames = "".join(json.dumps(row) + "\n" for row in requests).encode()
    run = subprocess.run([sys.executable, "-B", "-m", "anti_tsv.server", "--db", str(db),
                          "--role", role], input=frames, cwd=ROOT, capture_output=True, check=True, timeout=30)
    return [json.loads(line) for line in run.stdout.splitlines()]


def discovery_and_skills():
    meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {}}
    roles = ("liaison", "developer", "testops", "reviewer", "owner",
             "rehearsal", "rehearsal-baseline", "rehearsal-lesson")
    seen = set()
    stats = {}
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "nothing-to-write.sqlite"
        for role in roles:
            def listing():
                request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": meta}}
                return wire(role, [request], db)[0]["result"]["tools"]
            first = listing()
            if first != listing():
                raise ValueError(f"{role} tool schemas changed between fresh processes")
            size = len(json.dumps(first, separators=(",", ":")).encode())
            if size > 8192:
                raise ValueError(f"{role} discovery exceeded the portfolio's 8 KiB descriptor budget")
            for descriptor in first:
                schema = descriptor["inputSchema"]
                if schema["additionalProperties"] or set(schema["required"]) != set(schema["properties"]):
                    raise ValueError(f"Open or ambiguous argument contract for {descriptor['name']}")
                seen.add(descriptor["name"])
            stats[role] = {"tools": len(first), "descriptor_bytes": size}
        if db.exists():
            raise ValueError("A pure discovery operation created a workflow database")
    for skill, methods in SKILLS.items():
        instructions = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        if not methods <= seen or any(f"`{method}`" not in instructions for method in methods):
            raise ValueError(f"{skill} no longer routes to the shipped methods")
    return stats


GATES = {"runtime_boundaries": boundaries, "archive_trace_parity": trace_provenance,
         "schema_skill_and_discovery_budget": discovery_and_skills}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = {}
    for gate, check in GATES.items():
        try:
            report[gate] = {"passed": True, "evidence": check()}
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            report[gate] = {"passed": False, "error": str(error)}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for gate, result in report.items():
            print(("PASS" if result["passed"] else "FAIL"), gate, result.get("error", ""))
    return int(any(not result["passed"] for result in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
