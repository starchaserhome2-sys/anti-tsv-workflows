# Dots calendar coverage with Codex and GPT-6.2 Astra

**Ntshembho Mhlongo · Simulate Learning · Dots-MLQAHFTSS · 11 December 2026**

Two fresh Codex reviewers configured for **GPT-6.2 Astra** (`gpt-6.2-astra`, medium reasoning) checked five new calendar reports. Each correctly held two reports and accepted three. The reviewer with a lesson from the repair scored **5/5**, matching the **5/5** baseline. [Model request](study.json#L1-L19) · [Review decisions](#what-the-codex-reviewers-decided) · [Compare both Codex studies](../README.md)

Can a reviewer trust a green test run to claim that a market-data window is complete? We used the Anti-TSV MCPs on the Dots calendar coverage implementation, its native tests and one downstream study scheduler. The archived implementation passed all 13 of its contemporary tests. It failed **10 of 11 later timezone cases**. The maintained implementation passed the full **24/24**. A second experiment showed why both the verdict and its supporting data matter. A changed candidate retained the exact list of missing minutes while declaring coverage complete. [Recorded runs and MCP evidence](evidence.json)

## What TestOps returned to the developer

The work order asked whether a precise version of the calendar implementation met the same 24 native tests. Each candidate ran in a new Python process. The tests cover expected open bars, closed sessions, gap boundaries, timezone metadata and clock changes. Rows below use the same test files, including the later timezone regressions.

| Candidate submitted by digest | Native checks | Decision recorded by the owner role |
| --- | ---: | --- |
| Archived Dots source at Git commit `901d115a2d2bb15801a045fc0356934a84bbc9f3` | 14/24 | Returned at revision 5. Ten malformed-timezone cases failed. |
| Controlled change to the maintained source | 23/24 | Returned at revision 9. Two missing open-session minutes were classified as complete. |
| Maintained working source, SHA-256 beginning `874f64175c10` | 24/24 | Accepted at revision 13 for this contract. A fresh process recovered both earlier failed receipts. |

The **historical failure** arose without introducing a fault. Five malformed timezone values were tested through each of two entry points. The contract calls for an indeterminate timestamp or unknown coverage while retaining the available evidence. The older implementation raised errors on those inputs. The later suite's valid UTC control passed on both versions. The maintained module and later test file came from the working checkout and are identified by their file hashes. Checking out the historical commit alone does not recreate the maintained snapshot. [Candidate identities, native test results and environment](evidence.json)

The **controlled change** altered one classification in a disposable copy. In a five-minute open session, bars were present at 00:00, 00:03 and 00:04 UTC. Both candidates identified the missing interval from 00:01 up to 00:03. The maintained API returned `GAP/INCOMPLETE`. The changed copy returned `COMPLETE`. A reviewer who checked only the list of missing minutes would have approved the wrong result.

## How the engineering team checked the evidence

| Engineering question | Tool or role | What the run established |
| --- | --- | --- |
| Where is the relevant behavior and who consumes it? | `search_source_passages`, `inspect_python_impact` | Source search returned four passages checked against the Git bytes. Within the four supplied working files, impact analysis identified two production callers and the native test helper. |
| Does the working code match the prior handoff? | `build_coding_handoff`, `compare_python_structure` | Across five selected paths, the handoff found one modification, three additions and one removal. Comparing the old and new native test locations showed identical bytes. The structural comparison isolated changes in the coverage and timestamp-conversion functions. |
| Does the changed verdict reach a downstream caller? | `compare_contract_traces` | Ten paired calls produced one different outcome. All three actual F13 study-scheduler calls agreed across candidates. They returned five expected closes for an open schedule, two for a mixed schedule, and an unknown result with zero closes for a calendar-version mismatch. |
| Does the passing receipt belong to this candidate? | `audit_verification_evidence` | The process exit matched the original candidate. Reusing that green result against the changed candidate produced `unresolved` with a stale snapshot. |
| Can a proposed recovery be independently checked? | `preview_python_body_recovery` | A stale digest was refused. With the correct digest, the proposed body restored the exact maintained bytes in a temporary copy. All 13 original contract tests then passed. |

The F13 study scheduler intentionally computes *expected* closes before observations arrive. A known schedule can therefore coexist with missing observations. The changed coverage verdict was observable at the calendar API. These three scheduler calls continued to return the same schedule. The second production caller was identified by static inspection. [Ten paired outcomes and selected source paths](evidence.json)

## How the employees handed off the work

The **requirements liaison** froze the calendar contract and the verifier identity. The **developer role** submitted each candidate by SHA-256. **TestOps** staged the submitted bytes and ran pytest itself. The **reviewer** recorded why the evidence supported return or acceptance. The **change owner** recorded the disposition. Each step crossed MCP stdio into a fresh server process, and the next role reopened the same SQLite case. The role transitions were driven by a deterministic client. The paired reviewer study below used actual Codex sessions. [Replay driver](run.py) · [Native test profile](profile.py)

The portfolio's original server accepts the TSV configuration-observer requirement. An actual calendar work order sent to that endpoint was rejected. For this study we added a calendar profile that supplies the real Dots tests and candidate identities to the existing handoff, qualification and rehearsal tools. That keeps a passing configuration-fake result from being mistaken for Dots evidence. The study ran on Windows with CPython 3.13.7, pytest 9.1.1 and tzdata 2025.2 using synthetic timestamps. Its acceptance applies to the scoped calendar contract. [Profile boundary and verification receipts](evidence.json)

## What the Codex reviewers decided

A facilitator tied one lesson to accepted revision 13. A candidate can preserve the gap evidence while reporting the wrong verdict, and a closed session can legitimately contain no bars. Two fresh Codex assessors then received the same five new calendar incidents and the same decision rules. Only one received that lesson. Both had to commit an accept-or-hold decision and supporting observation for every incident before the scorer released the key. The exercise measures decisions on these five packets. [Packet generator](packets.py) · [Research method](../simulate-learning.md)

| Incident | What the evidence supported | Baseline | With lesson |
| --- | --- | --- | --- |
| [c53](study.json#L274-L291) | Conflicting open and closed periods made coverage indeterminate. | Accept | Accept |
| [k26](study.json#L292-L309) | The caller checked an extra bar outside the requested window. All three required starts were present. | Hold | Hold |
| [m41](study.json#L310-L327) | All four required starts were present despite a duplicate and a disabled interval. | Accept | Accept |
| [p17](study.json#L328-L345) | The report claimed complete coverage. Starts at minutes 2 and 8 were missing, and minute 6 fell in a closed session. | Hold | Hold |
| [r82](study.json#L346-L364) | The calendar was absent, so the expected coverage was unknown. | Accept | Accept |

The reviewers held `k26` and `p17` for opposite errors. One report invented a gap and the other concealed two. Both decisions required reconstructing the set of expected observations. [Inputs as supplied to Codex](study.json#L20-L162)

Codex CLI `0.177.0-alpha.2.1` ran the baseline first (28.11 seconds), followed by the lesson session (28.08 seconds). Each made six successful MCP calls. The lesson added **zero correct decisions**. The baseline already reached the maximum, and one pair in a fixed order leaves the general learning effect unresolved. [Session receipts](study.json#L163-L238) · [Paired scorecard](study.json#L239-L367)

## Inspect or repeat the run

The public evidence includes the three candidate dispositions, native failures, caller observations and verifier identities. The paired scorecard includes the ten reviewer judgments. To rerun the native qualification, use a trusted Dots checkout with the exact bytes listed in the evidence, access to the historical Git object, Python, pytest and tzdata. Run the following from the public portfolio checkout. The optional model run also requires a signed-in Codex CLI with access to the specified model.

```sh
python -m research.dots_calendar.run replay --checkout "/path/to/Dots-MLQAHFTSS" --output qualification.json
python -m research.dots_calendar.run replay --checkout "/path/to/Dots-MLQAHFTSS" --model gpt-6.2-astra --output paired-run.json
```

The verifier runs in temporary copies and checks the input hashes. The report covers local behavior on synthetic data. Broker connectivity, trading performance and release readiness were outside the run.
