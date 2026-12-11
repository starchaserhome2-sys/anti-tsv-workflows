"""Exercise the installed Hermes Agent tool registry, with a temporary HERMES_HOME."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from config import configuration


def run(root, server_python):
    os.environ["HERMES_HOME"] = str(root)
    from tools.mcp_tool_discovery import discover_mcp_tools
    from tools.mcp_tool_lifecycle import shutdown_mcp_servers
    from tools.registry import registry

    # The driver imports the checkout's shared acceptance scenario. The servers
    # run using the independently installed package in server_python.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from anti_tsv.demo import perform

    db = root / "qualification.sqlite"
    roles = ["liaison", "developer", "testops", "reviewer", "owner"]
    configs = [configuration("hermes", role, db, server_python) for role in roles]
    (root / "config.yaml").write_text("mcp_servers:\n" + "\n".join(s.split("\n", 1)[1] for s in configs),
                                     encoding="utf-8")
    tools = discover_mcp_tools(["tsv_" + role for role in roles])
    try:
        def call(_database, role, tool, args):
            nonlocal tools
            if tool == "read_change":
                shutdown_mcp_servers()
                tools = discover_mcp_tools(["tsv_developer"])
            name = f"mcp__tsv_{role}__{tool}"
            if name not in tools:
                raise RuntimeError(f"Missing {name} in discovered tools: {tools}")
            result = registry.dispatch(name, args)
            envelope = json.loads(result) if isinstance(result, str) else result
            if "error" in envelope:
                raise RuntimeError(f"{name}: {envelope['error']}")
            return json.loads(envelope["result"])

        return perform(db, "native", call=call, client="Hermes Agent registry", protocol="host-negotiated stdio")
    finally:
        shutdown_mcp_servers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_python", type=Path, help="Absolute path to the Python with anti-tsv-workflows installed")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tsv-hermes-") as workspace:
        print(json.dumps(run(Path(workspace), options.server_python.resolve()), indent=2))
