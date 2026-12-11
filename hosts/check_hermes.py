"""Exercise the installed Hermes Agent tool registry, with a temporary HERMES_HOME."""

import argparse
import json
import os
from pathlib import Path
import tempfile

from config import configuration


def run(root, server_python):
    os.environ["HERMES_HOME"] = str(root)
    from tools.mcp_tool_discovery import discover_mcp_tools
    from tools.mcp_tool_lifecycle import shutdown_mcp_servers
    from tools.registry import registry

    db = root / "qualification.sqlite"
    configs = [configuration("hermes", role, db, server_python) for role in ("liaison", "developer")]
    (root / "config.yaml").write_text(configs[0] + "\n" + configs[1].split("\n", 1)[1], encoding="utf-8")
    tools = discover_mcp_tools(["tsv_liaison", "tsv_developer"])
    try:
        def call(name, args):
            if name not in tools:
                raise RuntimeError(f"Missing {name} in discovered tools: {tools}")
            result = registry.dispatch(name, args)
            envelope = json.loads(result) if isinstance(result, str) else result
            if "error" in envelope:
                raise RuntimeError(f"{name}: {envelope['error']}")
            return json.loads(envelope["result"])

        opened = call("mcp__tsv_liaison__open_change", {"case_id": "native", "operation_id": "open",
                                                       "requirement": "config-observer-parity-v1"})
        observed = call("mcp__tsv_developer__read_change", {"case_id": "native"})
        if observed != opened or observed["revision"] != 1:
            raise RuntimeError("Developer received a different work order")
        print("Hermes discovered both role servers, opened the work order and read revision 1 as developer.")
    finally:
        shutdown_mcp_servers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_python", type=Path, help="Absolute path to the Python with anti-tsv-workflows installed")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tsv-hermes-") as workspace:
        run(Path(workspace), options.server_python.resolve())
