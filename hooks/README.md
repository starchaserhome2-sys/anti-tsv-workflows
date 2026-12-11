# Assign a case to a worker

These command hooks check the case ID on each workflow MCP call. For rehearsal they also check the study ID and the source case when opening a study. This catches a worker resuming the wrong commission before a write reaches the journal. The MCP server independently enforces role, revision and evidence requirements. A worker with access to the SQLite file or permission to launch another role is a trusted local operator.

Generate a configuration fragment with the Python interpreter that has the package installed. Supply your case, study and a local audit file in an existing directory. Omitting `--study` limits the worker to the repair case.

```sh
python -m anti_tsv.hooks codex config --case observer-repair --study transfer-01 --audit audit.sqlite
python -m anti_tsv.hooks antigravity config --case observer-repair --study transfer-01 --audit audit.sqlite
python -m anti_tsv.hooks hermes config --case observer-repair --study transfer-01 --audit audit.sqlite
```

| Client | Where the generated fragment goes |
| --- | --- |
| Codex | Merge the entries into `.codex/hooks.json` in a trusted project. Review the commands when the client asks. [Codex hooks](https://learn.chatgpt.com/docs/hooks) |
| Antigravity CLI | Merge the named hook into the project's `.agents/hooks.json`. Both direct calls and the lazy `call_mcp_tool` wrapper are matched. [Antigravity hooks](https://antigravity.google/docs/hooks/) |
| Hermes Agent | Merge the generated `hooks` mapping into the profile's `config.yaml`. JSON is valid YAML. Preserve existing handlers for the same events. [Hermes shell hooks](https://hermesagent.com/docs/user-guide/features/hooks) |

Use the `tsv_<role>` server names in the [host setup](../hosts/README.md). The post hook records one row per observed host invocation with a session and call ID. The row contains a hashed correlation key, host, server, tool and assignment. Duplicate delivery keeps one row. Missing correlation leaves no row. A post event establishes that the host observed the call. Use `read_change` for its actual business outcome. The hooks cover the named MCP calls. File editing and shell permissions belong to the host.
