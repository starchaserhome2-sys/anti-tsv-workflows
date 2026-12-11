"""Print a single-role MCP config fragment for a host. Never modify host settings."""

import argparse
import json
from pathlib import Path
import sys


def configuration(host, role, db, python):
    name = "tsv_" + role.replace("-", "_")
    server = {"command": str(python), "args": ["-m", "anti_tsv.server", "--role", role, "--db", str(db)]}
    if host == "codex":
        args = json.dumps(server["args"], ensure_ascii=False)
        command = json.dumps(server["command"], ensure_ascii=False)
        return f"[mcp_servers.{name}]\ncommand = {command}\nargs = {args}"
    if host == "antigravity":
        return json.dumps({"mcpServers": {name: server}}, ensure_ascii=False, indent=2)
    # JSON is also a valid YAML document. Use block style to make merging into an
    # existing Hermes config easy and JSON-quote path values for Windows readers.
    command = json.dumps(server["command"], ensure_ascii=False)
    args = json.dumps(server["args"], ensure_ascii=False)
    return f"mcp_servers:\n  {name}:\n    command: {command}\n    args: {args}"


def main():
    from anti_tsv.server import ROLES

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=["codex", "antigravity", "hermes"])
    parser.add_argument("role", choices=ROLES)
    parser.add_argument("--db", required=True, type=Path)
    options = parser.parse_args()
    print(configuration(options.host, options.role, options.db.resolve(), sys.executable))


if __name__ == "__main__":
    main()
