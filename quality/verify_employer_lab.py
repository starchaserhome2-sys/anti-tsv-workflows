"""Check the public walkthrough against the actual command, journal and wire receipts."""

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from contextlib import closing
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def verify(directory):
    summary = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    markdown = (directory / "report.md").read_text(encoding="utf-8")
    if markdown != (ROOT / "employer_lab/SAMPLE_RUN.md").read_text(encoding="utf-8"):
        raise ValueError("The public walkthrough differs from the observed before/after report.")
    succeeded = set()
    advertised = {}
    exchanges = (directory / "mcp.jsonl").read_text(encoding="utf-8").splitlines()
    for line in exchanges:
        record = json.loads(line)
        role = record["role"]
        requests = [r for r in record["requests"] if "id" in r]
        for request, reply in zip(requests, record["responses"], strict=True):
            if request["id"] != reply["id"]:
                raise ValueError("The recorded request and response have different IDs.")
            result = reply.get("result", {})
            if request["method"] == "tools/list" and "tools" in result:
                advertised[role] = {t["name"] for t in result["tools"]}
            elif request["method"] == "tools/call" and result.get("isError") is False:
                succeeded.add((role, request["params"]["name"]))
    reported = {(row["role"], row["tool"]) for row in summary["successful_role_tools"]}
    listed = {(role, tool) for role, tools in advertised.items() for tool in tools}
    if len(advertised) != 8 or succeeded != listed or reported != succeeded:
        raise ValueError("The transcript does not substantiate the published tool coverage.")
    with closing(sqlite3.connect(f"{(directory / 'workflow.sqlite').as_uri()}?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT snapshot FROM config_parity_events WHERE case_id = 'rollout-repair' "
                          "AND action = 'record_disposition' ORDER BY revision").fetchall()
    decisions = [json.loads(row[0])["decision"] for row in rows]
    if decisions != ["return", "return", "return", "accept"]:
        raise ValueError(f"Unexpected owner dispositions: {decisions}")
    print(f"Verified {len(summary['observations'])} observations, {len(succeeded)} role/tool pairs, "
          f"{len(exchanges)} stdio exchanges and the four candidate dispositions.")


def main():
    with TemporaryDirectory(prefix="catalogue lab ") as parent:
        subprocess.run([sys.executable, "-m", "employer_lab", "--output", parent], cwd=ROOT,
                       stdout=subprocess.DEVNULL, check=True, timeout=360)
        directory, = Path(parent).iterdir()
        verify(directory)


if __name__ == "__main__":
    main()
