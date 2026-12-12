# Run the Six Vessel workflow in Codex

Run the five-role repair through the Codex app-server, or inspect two studies that ask whether a lesson from an accepted repair helps Codex reviewers judge unfamiliar incidents.

## Check the MCP handoffs

From the repository root, use a Python 3.10+ virtual environment with `codex` on your PATH.

```sh
python -m pip install .
python hosts/check_codex.py
```

The [driver](check_codex.py) starts a temporary Codex profile and calls the app-server directly. Python selects each tool and supplies the review decisions. TestOps executes the verifier. A second app-server reads the accepted case from the same temporary SQLite journal. This check uses **zero model turns**.

Compare the printed JSON with the [recorded Codex run](codex-run.json) from 11 December 2026 on Windows with CLI `0.177.0-alpha.2.1`. The first candidate passed 1/7 checks and matched 1/6 traces at revision 3. The repair passed 7/7 and matched 6/6 at revision 7. Look for `fresh_session_revision` equal to `9` and `fresh_session_status` equal to `ACCEPTED`.

## Inspect the GPT-6.2 Astra reviewer studies

Both studies requested **GPT-6.2 Astra** (`gpt-6.2-astra`) at medium reasoning effort through Codex CLI `0.177.0-alpha.2.1`. In each study, one fresh session received the baseline packet and a second received the same incidents plus the lesson. Each session called `read_trial` once and `submit_judgment` five times.

| Review task | Baseline | With lesson | MCP calls and judgments |
| --- | ---: | ---: | --- |
| [Six Vessel observer callbacks](../research/rehearsal.md) | 5/5 | 5/5 | [TSV scorecard](../research/rehearsal/codex-trial.json) |
| [Dots calendar coverage](../research/dots_calendar/README.md) | 5/5 | 5/5 | [Dots scorecard](../research/dots_calendar/study.json) |

Both baselines reached the maximum score. The observed gain was zero in each pair. Inspect `model_requested`, `session_receipts` and `scorecard` in each record.

To repeat the TSV study, use a signed-in Codex CLI with access to the requested model and choose a new output filename. The runner provisions both sessions and their MCP endpoints automatically. The Dots study also requires the [matching Dots checkout and tests](../research/dots_calendar/README.md).

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

## Give one Codex worker a role

For an interactive session, generate a TOML entry for the requirements liaison. The generator prints the absolute interpreter and database paths.

```sh
python hosts/config.py codex liaison --db qualification.sqlite
```

Merge the printed entry into a trusted project's `.codex/config.toml` or your profile's `config.toml`. Copy the three directories under [skills](../skills/) into the project's `.agents/skills/`. Start a fresh Codex CLI session and check `/mcp` for `tsv_liaison`. [Codex MCP setup](https://developers.openai.com/codex/mcp/) · [Codex skills](https://developers.openai.com/codex/skills/)

Try this first handoff in a fresh journal.

> Use $tsv-engineering-handoff as the requirements liaison. Call open_change for case_id observer-repair with operation_id commission. Use the requirement from the skill. Report the approved edit, the acceptance criteria, the revision and the next owner.

The liaison should return an open case at revision 1 assigned to the developer. Generate a `developer` entry against the same journal for the next worker. Ask that worker to call `read_change` on `observer-repair` before submitting a candidate.

| Role argument for `hosts/config.py` | Codex skill | Responsibility |
| --- | --- | --- |
| `liaison`, `developer` | `$tsv-engineering-handoff` | Issue the work order and submit the exact candidate. |
| `testops`, `reviewer`, `owner` | `$tsv-repair-qualification` | Run checks, review the receipt and decide whether to accept. |
| `rehearsal`, `rehearsal-baseline`, `rehearsal-lesson` | `$tsv-incident-rehearsal` | Open and score the study through the facilitator. Give each assessor its own session and assigned endpoint. |

Keep the same absolute journal path across workers. The server fixes the role at launch. Operators with direct access to the journal and interpreter are trusted. The generator replaces hyphens with underscores in server names, for example `tsv_rehearsal_baseline`.

A separate Codex probe loaded the handoff skill. Its temporary project had untrusted hooks, so both the assigned and off-case writes reached the journal. [Skill and hook evidence](employee-guidance.md) · [Optional case assignment](../hooks/README.md)

With a wheel-only install, locate the interpreter's data directory with `python -c "import sysconfig; print(sysconfig.get_path('data'))"`. The installed guidance, host configuration generator and skills are under `share/anti-tsv-workflows/` beneath that directory. Run the installed `hosts/config.py` using that interpreter.

[Historical compatibility checks for other clients](compatibility.md) · [MCP protocol checks](../tests/test_protocol.py)
