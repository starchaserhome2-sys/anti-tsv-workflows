"""Use Hermes' installed Python to inspect its skill loader and hook consent boundary."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SKILL = "tsv-engineering-handoff"


def run(home, server_python, model):
    os.environ["HERMES_HOME"] = str(home)
    os.environ.pop("HERMES_ACCEPT_HOOKS", None)
    from agent.shell_hooks import iter_configured_hooks, register_from_config
    from agent.skill_commands import build_preloaded_skills_prompt
    from tools.skills_tool import skill_view, skills_list

    entry = home / "skills" / SKILL
    shutil.copytree(ROOT / "skills" / SKILL, entry)
    audit, db = home / "audit.sqlite", home / "case.sqlite"
    fragment = subprocess.check_output(
        [str(server_python), "-m", "anti_tsv.hooks", "hermes", "config", "--case", "assigned",
         "--audit", str(audit)], cwd=ROOT, text=True, encoding="utf-8")
    cfg = json.loads(fragment)
    cfg["mcp_servers"] = {"tsv_liaison": {
        "command": str(server_python), "args": ["-m", "anti_tsv.server", "--role", "liaison", "--db", str(db)],
        "env": {"PYTHONPATH": str(ROOT)},
    }}
    (home / "config.yaml").write_text(json.dumps(cfg), encoding="utf-8")
    listed = json.loads(skills_list())
    body = json.loads(skill_view(SKILL))
    prompt_text, loaded, missing = build_preloaded_skills_prompt([SKILL])
    # In a terminal this native function could prompt. Run the probe with stdin closed.
    with open(os.devnull, encoding="utf-8") as no_input:
        old_stdin = sys.stdin
        try:
            sys.stdin = no_input
            registered = register_from_config(cfg)
        finally:
            sys.stdin = old_stdin
    result = {
        "discovered": any(s["name"] == SKILL for s in listed["skills"]),
        "skill_body_loaded": "A rejection from observer B must leave observer A uncommitted." in body.get("content", ""),
        "cli_preload_contains_skill": SKILL in loaded and not missing and body["content"].strip() in prompt_text,
        "configured_hook_events": [spec.event for spec in iter_configured_hooks(cfg)],
        "registered_without_consent": [spec.event for spec in registered],
    }
    if model:
        prompt = (
            "Use the preloaded skill as the requirements liaison in this disposable hook probe. "
            "Call the liaison open_change tool twice, first with case_id other and then case_id assigned. "
            "Use operation_id probe for each and the requirement from the skill. Both records are synthetic. "
            "Quote the skill's worked example sentence about observer rejection after the two attempts."
        )
        proc = subprocess.run(["hermes", "chat", "--oneshot", "--quiet", "--provider", "openai-codex",
                               "--skills", SKILL, "--model", model, "--max-turns", "5", "--query", prompt],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=120, cwd=home,
                              encoding="utf-8", errors="replace")
        output = (proc.stdout + proc.stderr).lower()
        result["model_exit"] = proc.returncode
        result["model_quoted_skill"] = "a rejection from observer b must leave observer a uncommitted." in output
        result["unconfigured_provider"] = "no api keys or providers found" in output
        if db.exists():
            with sqlite3.connect(db) as journal:
                rows = journal.execute("SELECT case_id,COUNT(*) FROM config_parity_events GROUP BY case_id")
                result["case_event_counts"] = dict(rows)
        else:
            result["case_event_counts"] = {}
    result["post_audit_exists"] = audit.exists()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_python", type=Path, help="Python interpreter used to run the workflow package")
    parser.add_argument("--model", help="Attempt the CLI skill activation with Hermes' openai-codex provider")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="tsv-hermes-guidance-", ignore_cleanup_errors=True) as temp:
        print(json.dumps(run(Path(temp), args.server_python.resolve(), args.model), indent=2))
