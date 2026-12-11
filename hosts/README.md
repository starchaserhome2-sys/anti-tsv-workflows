# Connect a workflow role to an MCP host

Install from a checkout with `python -m pip install .` in the interpreter you want the host to launch. From the repository root, print a configuration fragment for **one employee's** session. Each fragment embeds the absolute interpreter and journal paths, so it also works when the host starts in another directory.

```sh
python hosts/config.py codex liaison --db qualification.sqlite
python hosts/config.py antigravity testops --db qualification.sqlite
python hosts/config.py hermes developer --db qualification.sqlite
```

With a wheel-only install, locate the interpreter's data directory with `python -c "import sysconfig; print(sysconfig.get_path('data'))"`. The installed guidance, host configuration generator and skills are under `share/anti-tsv-workflows/` beneath that directory. Run the installed `hosts/config.py` using that interpreter.

Use the same journal path for the five repair employees and the rehearsal facilitator. Use a separate session for each blind assessor. An endpoint is a local process launched with a fixed role. Anyone with operating-system access to that journal and interpreter is a trusted operator.

| Host | Where to merge the printed server entry | How the agent addresses the tool |
| --- | --- | --- |
| Codex | `.codex/config.toml` in a trusted project, or the profile's `config.toml`. Start a fresh session. | The agent sees names such as `mcp__tsv_liaison__open_change`. The app-server API takes `server="tsv_liaison"` and `tool="open_change"`. [OpenAI MCP guide](https://developers.openai.com/codex/mcp/) |
| Google Antigravity CLI | `.agents/mcp_config.json` in the workspace, under `mcpServers`. The interactive `/mcp` panel shows connection status and tools. | Eager mode exposes `mcp_tsv_liaison_open_change`. The lazy wrapper uses `call_mcp_tool` with the server, tool and arguments. [Google MCP guide](https://antigravity.google/docs/mcp/) |
| Nous Hermes Agent | The profile's `config.yaml`, under `mcp_servers`. Try `hermes mcp test tsv_developer`. | Hermes registered `mcp__tsv_developer__read_change` in the tested version. [Nous MCP guide](https://hermesagent.com/docs/user-guide/features/mcp) |

Choose `liaison`, `developer`, `testops`, `reviewer` or `owner` for repair qualification. Use `rehearsal` to open or score a study, and `rehearsal-baseline` or `rehearsal-lesson` for an assessor. The config generator turns hyphens into underscores in host names, for example `tsv_rehearsal_baseline`.

## Load the role instructions and hooks

Copy the three subdirectories in [skills](../skills/) into the worker project's `.agents/skills/` directory. For example, in a fresh Codex liaison session invoke `$tsv-engineering-handoff` and supply the case ID. Antigravity CLI exposes `/tsv-engineering-handoff` after startup or `/skills reload`. In a trusted Git project Hermes exposes the same slash command. Its profile can also point `skills.external_dirs` at this checkout's `skills/` directory. Use `tsv-repair-qualification` for review and `tsv-incident-rehearsal` for a study. [Codex skills](https://developers.openai.com/codex/skills/) / [Antigravity skills](https://antigravity.google/docs/skills/) / [Hermes skills](https://hermesagent.com/docs/user-guide/features/skills)

The [observed skill-loading and hook-trust results](employee-guidance.md) show which instructions the tested Codex and Hermes workers actually received.

The [case-assignment hook setup](../hooks/README.md) generates host-specific pre- and post-tool commands. A worker assigned `observer-repair` should receive a denial when it tries to write a different case. Only an allowed call with a host correlation ID produces the corresponding audit receipt.

## Client evidence

These runs used Windows on 11 December 2026. The stdio server implements per-request metadata for `2026-07-28` and the legacy initialize exchange for `2025-11-25` and `2025-06-18`. [Protocol contract tests](../tests/test_protocol.py) / [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)

| Client and surface | Evidence on this machine |
| --- | --- |
| Codex CLI `0.177.0-alpha.2.1`, app-server | A deterministic driver opened five native endpoint connections and called all nine transitions. At revision 3 the seed passed 1/7 checks and matched 1/6 traces. At revision 7 the correction passed 7/7 and matched 6/6. A second app-server and ephemeral thread read the identical accepted dossier at revision 9. [Driver](check_codex.py) / [Recorded run](codex-run.json) |
| Codex CLI `0.177.0-alpha.2.1`, model sessions | Two separate assessor sessions used the rehearsal endpoints. Each read its packet and submitted five judgments. The study records its model, skill input and outcomes. [Paired assessor run](../research/rehearsal/codex-trial.json) |
| Hermes Agent `0.21.4` at upstream `836b5f82`, Python runtime used by the CLI | Its discovery and registered tool-dispatch functions completed all nine repair transitions across five endpoints. The seed produced 1/7 and 1/6, and the corrected candidate produced 7/7 and 6/6. After shutting down all connections, a fresh developer connection read the accepted dossier at revision 9 with the same SHA-256 as Codex. The driver calls Hermes' registry directly. [Driver](check_hermes.py) / [Recorded run](hermes-run.json) |
| Google Antigravity SDK `0.1.24`, native local harness | A scripted loopback model selected the advertised eager tool twice. SDK pre/post callbacks invoked the generated case-assignment commands. The off-case request wrote zero events. The allowed request opened the assigned case, named the developer and produced one correlated audit receipt. The SDK probe adapts typed callbacks to the command payload and uses actual host call IDs. [Driver](check_antigravity.py) / [Google SDK MCP](https://antigravity.google/docs/sdk/mcp/) / [Google SDK hooks](https://antigravity.google/docs/sdk/lifecycle/) |
| Google Antigravity CLI `1.5.29`, ACP v1 model turn | The CLI accepted a local stdio server in an isolated ACP session, completed a model turn and wrote exactly one liaison `open_change` event. An independently started Codex app-server then called `read_change` through its developer endpoint against that same journal. All 14 snapshot fields matched and the single event named the liaison. CLI hook-file loading remains unverified. An earlier print-mode attempt on `1.1.24` timed out. [Driver](check_antigravity_cli.py) / [Recorded run](antigravity-cli-run.json) / [Google ACP guide](https://antigravity.google/docs/ide/extensions/acp/) |

To repeat the Codex run, use the Python environment with the workflow installed and run `python hosts/check_codex.py`. For Hermes, run `hosts/check_hermes.py` with Hermes Agent's own Python interpreter, passing the absolute path to the workflow Python as the sole argument. To reproduce the Antigravity CLI to Codex handoff using the CLI's configured model access, run `python hosts/check_antigravity_cli.py --codex-readback` with the workflow environment active and `agy` on PATH. For the separate Antigravity SDK probe, install `google-antigravity==0.1.24` in a separate virtual environment and use that environment to run `hosts/check_antigravity.py`, again passing the workflow Python path. Each driver allocates temporary local state. SDK and Hermes dependencies are needed only for their respective native checks.
