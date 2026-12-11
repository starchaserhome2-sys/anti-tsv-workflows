# TestOps incident rehearsal

*Simulate Learning* models an enterprise by describing the work each employee performs and what another employee can accept. In this workflow a TestOps lead turns a verified repair into a short diagnostic lesson. A fresh reviewer applies the assigned context to unfamiliar incidents. The facilitator receives a paired scorecard and can decide whether to retain, narrow or retire the lesson. [Ntshembho Mhlongo's research and attribution](simulate-learning.md)

## From a real repair to a new judgment

| Employee | Input | Decision and handoff |
| --- | --- | --- |
| Lead TestOps Engineer acting as facilitator | The accepted TSV configuration-fake dossier, including its candidate and independent verification receipt | Write one lesson with a condition that could mislead. Freeze its text, source revision and assessor settings with `open_rehearsal`. |
| Two fresh TestOps assessors | The same five traces, transaction contracts, prompt and limits. One arm also receives the frozen lesson. | Each assessor calls `read_trial`, chooses **accept** or **hold** for every incident and supplies an observation. `submit_judgment` records each decision exactly once. The assessor can resume from its submitted incident IDs. |
| Facilitator | Ten frozen decisions | Call `score_rehearsal` to get the expected disposition, first mismatch, both reasons, false accepts and false holds. Read the reasons before deciding what belongs in the playbook. |

The original repair taught the team to compare the full callback trace even when a successful return looks convincing. The new exercise adds a case where two independent configuration changes overlap. A rule that demands a global validation barrier could block a sound implementation. The other cases exercise callback order, payload version, a legal lifecycle and partial rollback. These five purpose-built packets are held out from the original six-case repair fixture. Their public source makes the exercise reproducible. Future runs with assessors who have seen the packets require new cases. [Incident generator and adjudicator](../anti_tsv/rehearsal_cases.py)

## What the measurement establishes

Each incident supplies callback observations, a change identifier, observer registration order and any injected commit failure. The adjudicator derives the prescribed per-change event stream, checks the reported outcome and records the first differing event. It freezes these answers with the packet snapshot at study creation. Scoring uses that snapshot after both arms finish. Free-text reasons are available for human review. The score measures the decision alone.

An identical retry returns a receipt. A second, conflicting response for an already frozen incident fails, including concurrent submissions. A score request before the tenth judgment fails. The baseline endpoint cannot read the lesson or call the scorer. Launch each assessor in a separate host session with only its assigned MCP endpoint. The facilitator can inspect both arms and should stay outside those sessions. [Rehearsal implementation](../anti_tsv/rehearsal.py) · [Contract and integration tests](../tests/test_rehearsal.py)

## Paired Codex result · 11 December 2026

Both reviewers made all five decisions correctly. The additional lesson produced a difference of **zero correct decisions** in this pair. On the overlapping-transactions control, both assessors identified that the search callback belonged to change B, while ledger and audit belonged to C. They accepted the implementation because each change independently satisfied its contract. [Full scorecard with both reviewers' evidence](rehearsal/codex-trial.json)

| Condition | Correct decisions | False accepts | False holds | Native MCP calls | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 5/5 | 0 | 0 | 6 | 21.97 s |
| Frozen lesson | 5/5 | 0 | 0 | 6 | 25.93 s |

Codex CLI `0.177.0-alpha.2.1` ran two fresh sessions with `gpt-6.2-astra` requested at medium reasoning effort. Both received the same skill text directly in the prompt, complete acceptance contract and evidence. The facilitator ran the baseline first. Two setup attempts ended at the interactive-approval prompt before the baseline packet was delivered. The completed pair used invocation-scoped approval for the two assessor tools. The source repair was accepted at revision 9. This fixture reached its accuracy ceiling in the baseline arm. With one assessor per condition, fixed order and a shared fixture author, a general estimate of learning benefit remains open.

## Run the paired Codex experiment

From the repository root, use a signed-in Codex CLI and a model available to that account.

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

The runner earns a fresh accepted repair by replaying the five-role workflow over stdio. It opens the study, starts two independent, ephemeral Codex sessions in empty directories, and gives each the same skill, model settings and work budget. Each has a role-bound MCP and receives its own packet from `read_trial`. The runner retains the MCP call sequence, elapsed time, reported token usage, packet hashes and paired decisions. Results vary by model and run. A single pair can establish that the handoff and measurement work and report those two sessions' decisions. Estimating an effect on reviewers requires further independent sessions, counterbalanced order and new cases. [Reproduction script](rehearsal/run_codex.py)
