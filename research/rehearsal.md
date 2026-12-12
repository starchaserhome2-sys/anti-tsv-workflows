# TSV configuration review with Codex and GPT-6.2 Astra

**Ntshembho Mhlongo · Simulate Learning · 11 December 2026**

Can a reviewer catch an early commit without blocking legitimate concurrent work? Two fresh Codex sessions requested **GPT-6.2 Astra** (`gpt-6.2-astra`) at medium reasoning effort. Both caught the early commit and allowed two independent changes to overlap. Each got **5/5 decisions correct**, for a difference of **zero** with the lesson. [Run settings](rehearsal/codex-trial.json#L1-L18) · [Compare both Codex studies](README.md)

*Simulate Learning* models an enterprise by describing the work each employee performs and what another employee can accept. In this workflow a TestOps lead turns a verified repair into a short diagnostic lesson. A fresh reviewer applies the assigned context to unfamiliar incidents. The facilitator receives a paired scorecard and can decide whether to retain, narrow or retire the lesson. [Ntshembho Mhlongo's research and attribution](simulate-learning.md)

## From a real repair to a new judgment

| Employee | Input | Decision and handoff |
| --- | --- | --- |
| Lead TestOps Engineer acting as facilitator | The accepted TSV configuration-fake dossier, including its candidate and independent verification receipt | Write one lesson with a condition that could mislead. Freeze its text, source revision and assessor settings with `open_rehearsal`. |
| Two fresh TestOps assessors | The same five traces, transaction contracts, prompt template and limits. One reviewer also receives the frozen lesson. | Each assessor calls `read_trial`, chooses **accept** or **hold** for every incident and supplies an observation. `submit_judgment` records each decision exactly once. The assessor can resume from its submitted incident IDs. |
| Facilitator | Ten frozen decisions | Call `score_rehearsal` to get the expected disposition, first mismatch, both reasons, false accepts and false holds. Read the reasons before deciding what belongs in the playbook. |

The original repair taught the team to compare the full callback trace even when a successful return looks convincing. The new exercise adds a case where two independent configuration changes overlap. A rule that demands a global validation barrier could block a sound implementation. The other cases exercise callback order, payload version, a legal lifecycle and partial rollback. These five purpose-built packets are held out from the original six-case repair fixture. Their public source makes the exercise reproducible. Future runs with assessors who have seen the packets require new cases. [Incident generator and adjudicator](../anti_tsv/rehearsal_cases.py)

## What the measurement establishes

Each incident supplies callback observations, a change identifier, observer registration order and any injected commit failure. The adjudicator derives the prescribed per-change event stream, checks the reported outcome and records the first differing event. It freezes these answers with the packet snapshot at study creation. Scoring uses that snapshot after both arms finish. Free-text reasons are available for human review. The score measures the decision alone.

An identical retry returns a receipt. A second, conflicting response for an already frozen incident fails, including concurrent submissions. A score request before the tenth judgment fails. The baseline endpoint cannot read the lesson or call the scorer. Launch each assessor in a separate host session with only its assigned MCP endpoint. The facilitator can inspect both arms and should stay outside those sessions. [Rehearsal implementation](../anti_tsv/rehearsal.py) · [Contract and integration tests](../tests/test_rehearsal.py)

## What the two Codex reviewers saw

| Incident | Evidence that mattered | Baseline | With lesson |
| --- | --- | --- | --- |
| [h17](rehearsal/codex-trial.json#L147-L178) | Cache committed A-2 while audit still had to validate it. | Hold | Hold |
| [h28](rehearsal/codex-trial.json#L179-L198) | Search belonged to change B. Ledger and audit belonged to C. Each change satisfied its own ordering contract. | Accept | Accept |
| [h46](rehearsal/codex-trial.json#L199-L230) | Mirror validated D-2 and committed D-1. | Hold | Hold |
| [h63](rehearsal/codex-trial.json#L231-L249) | Reader, index and cache validated E-2 before any commit and committed in registration order. | Accept | Accept |
| [h85](rehearsal/codex-trial.json#L250-L276) | After archive failed, catalog rolled back and index stayed on the new version. | Hold | Hold |

The baseline reviewer already distinguished `h17` from `h28`. Applying the lesson too broadly would have introduced a false hold on `h28`. The second reviewer also accepted that case. [Input events](rehearsal/codex-trial.json#L281) · [Original reasons and scores](rehearsal/codex-trial.json#L113-L279)

## Session results

| Condition | Correct decisions | False accepts | False holds | Native MCP calls | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 5/5 | 0 | 0 | 6 | 21.97 s |
| Frozen lesson | 5/5 | 0 | 0 | 6 | 25.93 s |

Codex CLI `0.177.0-alpha.2.1` ran the baseline first. Both sessions received the same skill text directly in the prompt, acceptance contract and evidence. Two setup attempts ended at the interactive approval prompt before delivery of the baseline packet. The completed pair used approval scoped to the two assessor tools for that invocation. The source repair was accepted at revision 9. With one assessor per condition, fixed order and a perfect baseline, the size of any learning benefit remains open. [Session receipts](rehearsal/codex-trial.json#L37-L112)

## Run the paired Codex experiment

From the repository root, use a signed-in Codex CLI and a model available to that account.

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

The runner earns a fresh accepted repair by replaying the five-role workflow over stdio. It opens the study, starts two independent, ephemeral Codex sessions in empty directories, and gives each the same skill, model settings and work budget. Each has a role-bound MCP and receives its own packet from `read_trial`. The runner retains the MCP call sequence, elapsed time, reported token usage, packet hashes and paired decisions. Results vary by model and run. A single pair can establish that the handoff and measurement work and report those two sessions' decisions. Estimating an effect on reviewers requires further independent sessions, counterbalanced order and new cases. [Reproduction script](rehearsal/run_codex.py)
