"""Reproduce a host-coupled worker, stale tool catalogue and handoff across clients."""

import os
from pathlib import Path
import runpy
import subprocess
import sys

from .runner import LabToolError, ROOT


SAMPLES = Path(__file__).with_name("architecture_samples")


def worker(directory, host=None, *args):
    env = {**os.environ, "PYTHONNOUSERSITE": "1", "PYTHONPATH": str(host) if host else ""}
    return subprocess.run([sys.executable, "-B", "-S", "rollout.py", *args], cwd=directory,
                          env=env, text=True, capture_output=True, timeout=15)


def run(lab):
    coupled, portable = SAMPLES / "coupled", SAMPLES / "portable"
    locally = worker(coupled, SAMPLES / "workstation")
    elsewhere = worker(coupled)
    corrected = worker(portable, None, "catalog-v2")
    locally.check_returncode()
    corrected.check_returncode()
    if locally.stdout.strip() != "catalog-v2" or corrected.stdout != locally.stdout:
        raise RuntimeError("The two workers did not select the same search index")
    if elsewhere.returncode == 0 or "No module named 'workstation_sdk'" not in elsewhere.stderr:
        raise RuntimeError("The coupled worker did not reproduce the workstation-only dependency")
    gate = runpy.run_path(str(ROOT / "quality" / "fitness.py"))["boundary_errors"]
    broken, fixed = gate(coupled), gate(portable)
    if not any("host entry point" in e for e in broken) or not any("external runtime" in e for e in broken) or fixed:
        raise RuntimeError("The shipped import fitness gate did not distinguish the two workers")
    lab.record("A rollout worker only starts on its developer's workstation",
               "The IDE shim supplied catalog-v2 locally. A clean worker failed to import workstation_sdk.",
               "The architecture gate found both imports. The repaired consumer accepted the target as an input.",
               {"local_index": locally.stdout.strip(), "clean_error": elsewhere.stderr.strip().splitlines()[-1],
                "coupled_gate": broken, "portable_gate": fixed, "portable_index": corrected.stdout.strip()})

    order = lab.call("liaison", "open_change", case_id="catalog-handoff", operation_id="assign",
                     requirement="config-observer-parity-v1")
    try:
        lab.call("developer", "open_change", case_id="copied-from-liaison", operation_id="open",
                 requirement="config-observer-parity-v1")
    except LabToolError as error:
        if "Unknown tool for this role" not in str(error):
            raise
        refusal = str(error)
    else:
        raise RuntimeError("The developer inherited a write from the previous employee's catalogue")
    tools = lab.discover("developer")
    if "open_change" in tools or "submit_candidate" not in tools:
        raise RuntimeError("The developer catalogue does not expose the assigned operation")

    # A second client uses the older initialize exchange to recover the same work order.
    init, listed, read = lab.exchange("developer", [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-11-25", "clientInfo": {"name": "shift-reader", "version": "1"},
            "capabilities": {}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "read_change", "arguments": {"case_id": order["case_id"]}}},
    ])
    version = init["result"]["protocolVersion"]
    legacy_tools = {t["name"] for t in listed["result"]["tools"]}
    if version != "2025-11-25" or legacy_tools != set(tools) or read["result"]["structuredContent"] != order:
        raise RuntimeError("A fresh legacy client could not recover the full commission")
    lab.record("A new developer session keeps the previous employee's list of tools",
               f"The copied liaison operation failed on the developer endpoint: {refusal}.",
               "Fresh discovery exposed submit_candidate. A second client recovered the same frozen order.",
               {"case_id": order["case_id"], "revision": order["revision"], "next_owner": order["next_owner"],
                "requirement_sha256": order["requirement_sha256"], "developer_tools": sorted(tools),
                "legacy_protocol": version, "same_dossier": True})
