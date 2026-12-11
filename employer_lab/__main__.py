"""Run the employer's catalogue-rollout workbench against the local Anti-TSV servers."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
from pathlib import Path
from tempfile import mkdtemp

from .runner import Lab


SECTIONS = {
    "qualification": "Watch the faulty configuration fake change the search service. Qualify successive candidate implementations.",
    "handoffs": "Run a release desk through lost evidence, stale work, duplicate deliveries and competing employees.",
    "evidence": "Hand TestOps an incomplete or obsolete result and recover the independent receipt.",
    "rehearsal": "Try two scripted reviewers on five incidents and check their decisions against the independent scorer.",
    "assignment": "Dispatch calls with the wrong case ID and replay a post event through three host hook adapters.",
    "portability": "Move a host-coupled worker to a clean environment and recover a commission in a fresh MCP client.",
}
ROLES = ("liaison", "developer", "testops", "reviewer", "owner", "rehearsal",
         "rehearsal-baseline", "rehearsal-lesson")


def exercise(lab, only=None):
    sections = list(SECTIONS) if only is None else [only]
    if only == "rehearsal":
        sections.insert(0, "qualification")
    for name in sections:
        lab.section = name
        importlib.import_module(f"employer_lab.{name}").run(lab)
    receipts = {}
    if "qualification" in sections:
        receipts = json.loads((lab.directory / "qualification-receipts.json").read_text(encoding="utf-8"))
    candidates = []
    for name, submission in receipts.items():
        verified = submission["receipt"]
        candidates.append({"implementation": name, "checks": sum(r["passed"] for r in verified["checks"]),
                           "total_checks": len(verified["checks"]), "traces": sum(r["passed"] for r in verified["traces"]),
                           "total_traces": len(verified["traces"]), "disposition": submission["disposition"]})
    readback = {}
    if only is None:
        lab.section = "coverage"
        for role in ROLES:
            lab.discover(role)
        failed_at = receipts["seed"]["verification_revision"]
        # Every employee must be able to recover both the approved fix and the earlier failed receipt.
        for role, inventory in lab.inventories.items():
            if "read_change" not in inventory:
                continue
            current = lab.call(role, "read_change", case_id="rollout-repair")
            prior = lab.call(role, "read_revision", case_id=current["case_id"], revision=failed_at)
            if current["status"] != "ACCEPTED" or prior["verification"]["passed"] is not False:
                raise RuntimeError(f"{role} failed to recover the repair and its rejected predecessor")
            data = json.dumps([current, prior], sort_keys=True, separators=(",", ":")).encode()
            readback[role] = sha256(data).hexdigest()
        if len(set(readback.values())) != 1:
            raise RuntimeError("Employees reopened different versions of the shared evidence")
        advertised = {(role, tool) for role, inventory in lab.inventories.items() for tool in inventory}
        if lab.coverage != advertised:
            raise RuntimeError(f"Discovered and exercised role/tool pairs disagree: {sorted(lab.coverage ^ advertised)}")
    return {"format_version": 1, "sections": sections, "observations": lab.results, "candidate_results": candidates,
            "discovery": lab.inventories, "shared_readback_sha256": readback, "successful_role_tools": [
                {"role": role, "tool": tool} for role, tool in sorted(lab.coverage)]}


def markdown(report):
    lines = ["# Catalogue rollout incident report", "",
             f"This run recorded **{len(report['observations'])} before/after comparisons** "
             f"across {len(report['sections'])} sections.", ""]
    if report["shared_readback_sha256"]:
        lines.extend([f"Fresh MCP processes exercised all **{len(report['successful_role_tools'])} advertised role/tool pairs**. "
                      "All five repair employees recovered the same accepted dossier and original failed receipt.", ""])
    if report["candidate_results"]:
        lines.extend(["| Catalogue candidate | Acceptance checks | Matching traces | Owner disposition |",
                      "| --- | ---: | ---: | --- |"])
        for c in report["candidate_results"]:
            lines.append(f"| {c['implementation']} | {c['checks']}/{c['total_checks']} | "
                         f"{c['traces']}/{c['total_traces']} | {c['disposition']} |")
        lines.append("")
    for section in report["sections"]:
        lines.extend([f"## {section.capitalize()}", ""])
        for row in report["observations"]:
            if row["section"] != section:
                continue
            lines.extend([f"### {row['problem']}", "", f"**Before.** {row['baseline']}", "",
                          f"**With the workflow.** {row['workflow']}", ""])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="List the runnable sections")
    mode.add_argument("--only", choices=SECTIONS, help="Run one section; rehearsal first qualifies its source")
    mode.add_argument("--candidate", type=Path, help="Independently qualify a local fake_config.py you trust to execute")
    parser.add_argument("--output", type=Path, default=Path("lab-runs"), metavar="PARENT",
                        help="Create a fresh run directory here (default: lab-runs)")
    parser.add_argument("--json", action="store_true", help="Print the complete report as JSON")
    args = parser.parse_args(argv)
    if args.list:
        for name, description in SECTIONS.items():
            print(f"{name:<14} {description}")
        return
    if args.candidate is not None and not args.candidate.is_file():
        parser.error("Pass a readable local Python file as the candidate.")
    args.output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = Path(mkdtemp(prefix=f"rollout-{stamp}-", dir=args.output)).resolve()
    lab = Lab(directory)
    if args.candidate is not None:
        from .candidate import evaluate
        data = evaluate(lab, args.candidate)
        print(json.dumps({**data, "output_directory": str(directory)}, indent=2))
        return {"PASS": 0, "FAIL": 1, "UNRESOLVED": 2}[data["verdict"]]
    if not args.json:
        print(f"Running against a new journal in {directory}", flush=True)
    report = exercise(lab, args.only)
    text = markdown(report)
    (directory / "report.md").write_text(text, encoding="utf-8")
    data = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
    (directory / "report.json").write_text(data, encoding="utf-8")
    if args.json:
        print(data, end="")
    else:
        print(text)
        print(f"{len(lab.results)} observed problems. Open {directory / 'report.md'}")
        print("Detailed evidence: report.json, mcp.jsonl and workflow.sqlite in that run directory.")


if __name__ == "__main__":
    raise SystemExit(main())
