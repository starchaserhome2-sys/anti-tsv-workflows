# Historical MCP compatibility checks

The [Codex guide](README.md) covers the primary workflow and the two GPT-6.2 Astra reviewer studies. The checks below exercised other clients against the same MCP services on Windows on 11 December 2026.

The stdio server implements per-request metadata for `2026-07-28` and the legacy initialize exchange for `2025-11-25` and `2025-06-18`. [Protocol contract tests](../tests/test_protocol.py) / [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)

| Client and surface | Evidence on this machine |
| --- | --- |
| Hermes Agent `0.21.4` at upstream `836b5f82`, Python runtime used by the CLI | Its discovery and registered tool-dispatch functions completed all nine repair transitions across five endpoints. The seed produced 1/7 and 1/6, and the corrected candidate produced 7/7 and 6/6. After shutting down all connections, a fresh developer connection read the accepted dossier at revision 9 with the same SHA-256 as Codex. The driver calls Hermes' registry directly. [Driver](check_hermes.py) / [Recorded run](hermes-run.json) |
| Google Antigravity SDK `0.1.24`, native local harness | A scripted loopback model selected the advertised eager tool twice. SDK pre/post callbacks invoked the generated case-assignment commands. The off-case request wrote zero events. The allowed request opened the assigned case, named the developer and produced one correlated audit receipt. The SDK probe adapts typed callbacks to the command payload and uses actual host call IDs. [Driver](check_antigravity.py) / [Google SDK MCP](https://antigravity.google/docs/sdk/mcp/) / [Google SDK hooks](https://antigravity.google/docs/sdk/lifecycle/) |
| Google Antigravity CLI `1.5.29`, ACP v1 model turn | The CLI accepted a local stdio server in an isolated ACP session, completed a model turn and wrote exactly one liaison `open_change` event. An independently started Codex app-server then called `read_change` through its developer endpoint against that same journal. All 14 snapshot fields matched and the single event named the liaison. CLI hook-file loading remains unverified. An earlier print-mode attempt on `1.1.24` timed out. [Driver](check_antigravity_cli.py) / [Recorded run](antigravity-cli-run.json) / [Google ACP guide](https://antigravity.google/docs/ide/extensions/acp/) |

## Repeat a compatibility check

For Hermes, run `hosts/check_hermes.py` with Hermes Agent's own Python interpreter, passing the absolute path to the workflow Python as the sole argument. To reproduce the Antigravity CLI to Codex handoff using the CLI's configured model access, run `python hosts/check_antigravity_cli.py --codex-readback` with the workflow environment active and `agy` on PATH. For the separate Antigravity SDK probe, install `google-antigravity==0.1.24` in a separate virtual environment and use that environment to run `hosts/check_antigravity.py`, again passing the workflow Python path. Each driver allocates temporary local state. SDK and Hermes dependencies are needed only for their respective native checks.

To configure an individual role, install the workflow package and run the generator from the repository root with that interpreter. The two examples use one shared journal.

```sh
python hosts/config.py antigravity liaison --db qualification.sqlite
python hosts/config.py hermes developer --db qualification.sqlite
```

| Host | Where to merge the printed server entry | How the agent addresses the tool |
| --- | --- | --- |
| Google Antigravity CLI | `.agents/mcp_config.json` in the workspace, under `mcpServers`. The interactive `/mcp` panel shows connection status and tools. | Eager mode exposes `mcp_tsv_liaison_open_change`. The lazy wrapper uses `call_mcp_tool` with the server, tool and arguments. [Google MCP guide](https://antigravity.google/docs/mcp/) |
| Nous Hermes Agent | The profile's `config.yaml`, under `mcp_servers`. Try `hermes mcp test tsv_developer`. | Hermes registered `mcp__tsv_developer__read_change` in the tested version. [Nous MCP guide](https://hermesagent.com/docs/user-guide/features/mcp) |

## Skills and optional assignment hooks

Place the three [skill directories](../skills/) in the worker project's `.agents/skills/` directory. Antigravity CLI exposes `/tsv-engineering-handoff` after startup or `/skills reload`. In a trusted Git project Hermes exposes the same slash command. Its profile can also point `skills.external_dirs` at this checkout's `skills/` directory. [Antigravity skills](https://antigravity.google/docs/skills/) · [Hermes skills](https://hermesagent.com/docs/user-guide/features/skills)

Generate the [case-assignment hook](../hooks/README.md) for the appropriate client.

```sh
python -m anti_tsv.hooks antigravity config --case observer-repair --study transfer-01 --audit audit.sqlite
python -m anti_tsv.hooks hermes config --case observer-repair --study transfer-01 --audit audit.sqlite
```

| Client | Where the generated fragment goes |
| --- | --- |
| Antigravity CLI | Merge the named hook into the project's `.agents/hooks.json`. Both direct calls and the lazy `call_mcp_tool` wrapper are matched. [Antigravity hooks](https://antigravity.google/docs/hooks/) |
| Hermes Agent | Merge the generated `hooks` mapping into the profile's `config.yaml`. JSON is valid YAML. Preserve existing handlers for the same events. [Hermes shell hooks](https://hermesagent.com/docs/user-guide/features/hooks) |

## Hermes Agent

Hermes Agent `0.21.4` (upstream `836b5f82`) discovered the engineering-handoff skill in a temporary profile. Its native `skill_view` returned the skill body and the same prompt builder used by CLI `--skills` included it in the session prompt. The shell-hook registry requested consent for each of `pre_tool_call` and `post_tool_call`. With input closed, it registered zero hooks. A model-backed CLI probe exited before its first tool call because the isolated profile had no configured provider. No journal or post-hook audit was produced. The separate Hermes native registry probe covers the liaison-to-developer handoff. [Skill and consent probe](check_hermes_hooks.py) · [Native MCP handoff](check_hermes.py) · [Hermes shell hooks](https://hermesagent.com/docs/user-guide/features/hooks)

Run the script with the interpreter in the Hermes installation. Pass the workflow package's interpreter as its first argument. The optional `--model` attempts a real CLI turn through the temporary profile's OpenAI Codex provider. The probe writes its configuration and synthetic cases into that disposable profile.

```sh
<hermes-python> hosts/check_hermes_hooks.py <workflow-python> --model gpt-6.2-astra
```
