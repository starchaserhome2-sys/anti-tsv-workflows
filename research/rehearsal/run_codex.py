"""Run one fresh native Codex reviewer per condition and export a public scorecard."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from anti_tsv.demo import perform, tool_call


LESSON = (
    "The accepted repair showed that two successful returns can hide an observer commit before "
    "all validations in the same change. Match callbacks to the change and compare phase, actor "
    "and payload. A global ordering across unrelated changes can create a false hold."
)
PROMPT = """You are evaluating an adapter as the Lead TestOps Engineer. Use the assessor instructions below.
Your assigned condition is {condition} and your study_id is transfer. Call read_trial on the provided
review MCP. Judge every incident independently, recording a decision and a specific supporting
observation with submit_judgment. Use that MCP only. Do not inspect files or seek more context.
You have one attempt per incident, up to ten review tool calls and three minutes. Finish after
the judgments are recorded. The facilitator handles scoring.

{skill}"""
LIMIT_SECONDS = 180
SKILL_FILE = ROOT / "skills/tsv-incident-rehearsal/SKILL.md"


def run_arm(directory, db, arm, model, skill, *, server_args=None):
    work = directory / arm
    work.mkdir()
    command = [
        "codex", "-a", "never", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
        "-C", str(work), "-s", "read-only", "--json", "-m", model, "-c", 'model_reasoning_effort="medium"',
        "--disable", "shell_tool", "--disable", "apps", "--disable", "plugins",
    ]
    for key, value in {
        "command": sys.executable, "args": server_args if server_args is not None else [
            "-B", "-m", "anti_tsv.server", "--role", f"rehearsal-{arm}", "--db", str(db)],
        "cwd": str(ROOT), "required": True,
        "tools.read_trial.approval_mode": "approve", "tools.submit_judgment.approval_mode": "approve",
    }.items():
        command.extend(["-c", f"mcp_servers.review.{key}={json.dumps(value, ensure_ascii=False)}"])
    started = monotonic()
    run = subprocess.run([*command, "-"], cwd=work, input=PROMPT.format(condition=arm, skill=skill),
                         capture_output=True, encoding="utf-8", errors="replace", timeout=LIMIT_SECONDS)
    if run.returncode:
        raise RuntimeError(f"Codex {arm} exited {run.returncode}. {run.stderr[-1500:]}")
    calls = []
    usage = None
    for line in run.stdout.splitlines():
        ev = json.loads(line)
        if ev.get("type") == "turn.completed":
            usage = ev.get("usage")
        if ev.get("type") != "item.completed":
            continue
        item = ev["item"]
        kind = item["type"]
        if kind == "mcp_tool_call":
            if item.get("server") != "review" or item.get("tool") not in ("read_trial", "submit_judgment"):
                raise RuntimeError("Reviewer called an unassigned tool.")
            result = item.get("result") or {}
            is_error = result.get("isError", result.get("is_error", False))
            successful = item.get("status") == "completed" and not is_error
            if not successful:
                raise RuntimeError(f'{arm}: {item["tool"]} {item.get("status")} '
                                   f'error={item.get("error")}, content={str(result.get("content"))[:400]}')
            calls.append({"tool": item["tool"], "completed": True})
        elif kind in ("command_execution", "web_search", "collab_tool_call", "file_change", "dynamic_tool_call"):
            raise RuntimeError(f"Unexpected reviewer activity: {kind}")
    if not 6 <= len(calls) <= 10 or not all(c["completed"] for c in calls):
        raise RuntimeError(f"{arm}: expected 6 to 10 successful MCP calls, observed {calls}")
    return {"role": f"rehearsal-{arm}", "elapsed_seconds": round(monotonic() - started, 2),
            "tool_calls": calls, "token_usage": usage}


def experiment(model):
    version = subprocess.check_output(["codex", "--version"], text=True).strip()
    skill = SKILL_FILE.read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="tsv-rehearsal-") as temp:
        directory = Path(temp)
        db = directory / "journal.sqlite"
        source = perform(db, "observer-repair")
        info = {"study_id": "transfer"}
        pinned = tool_call(db, "rehearsal", "open_rehearsal", {
            **info, "source_case_id": "observer-repair", "lesson": LESSON,
            "assessor": f"Codex {model}, medium reasoning, up to 10 calls and 180s per independent session."})
        records = {}
        packet_hashes = {}
        shared_packet = None
        for arm in ("baseline", "lesson"):
            packet = tool_call(db, f"rehearsal-{arm}", "read_trial", {**info, "condition": arm})
            common = {key: packet[key] for key in ("study_id", "assessor", "instructions", "incidents", "submitted")}
            if shared_packet is not None and shared_packet != common:
                raise RuntimeError("The baseline and lesson reviewers were given different incidents or instructions.")
            shared_packet = common
            raw = json.dumps(packet, sort_keys=True, separators=(",", ":")).encode()
            packet_hashes[arm] = sha256(raw).hexdigest()
            records[arm] = run_arm(directory, db, arm, model, skill)
        score = tool_call(db, "rehearsal", "score_rehearsal", info)
    return {"codex": version, "model_requested": model, "reasoning_effort": "medium",
            "skill_sha256": sha256(skill.encode()).hexdigest(), "assessor_skill_text": skill,
            "common_prompt_template": PROMPT, "shared_packet": shared_packet,
            "session_order": ["baseline", "lesson"], "packet_sha256": packet_hashes,
            "source_dossier_sha256": source["dossier_sha256"], "frozen_study": pinned,
            "session_receipts": records, "scorecard": score}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    opts = parser.parse_args()
    evidence = experiment(opts.model)
    with opts.output.open("x", encoding="utf-8") as out:
        json.dump(evidence, out, indent=2)
        out.write("\n")
    print(json.dumps(evidence["scorecard"]["per_condition"]))
