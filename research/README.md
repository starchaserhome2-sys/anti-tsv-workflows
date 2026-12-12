# Simulate Learning · Can a repair lesson improve the next review?

**Ntshembho Mhlongo** · Independent applied AI research · 11 December 2026

I want to make an open-weight model useful at an enterprise task it struggles to perform on its own. My approach is to codify a specialist’s work in rules, tools and examples, then test whether the model makes better decisions on unfamiliar cases. [Research framework and authorship](simulate-learning.md)

I built the Codex MCP tools to demonstrate how The Six Vessel and Anti-TSV could support that work. The two studies below isolate one part of the idea. Once both reviewers have the same tools and decision rules, does giving one of them a written lesson improve its decisions?

**Result in brief.** The reviewers answered all ten cases correctly with the lesson and all ten without it. A perfect baseline leaves no room to measure an accuracy gain. [What I would test next with an open-weight model](#testing-an-open-weight-model)

## What the reviewers decided

| Study | Source of the lesson | Baseline | With lesson | Decisions changed | Evidence |
| --- | --- | ---: | ---: | ---: | --- |
| [TSV configuration review](rehearsal.md) | A test fake committed a change too early. Accepted repair at revision 9. | 5/5 | 5/5 | 0/5 | [Scorecard and reasons](rehearsal/codex-trial.json#L113-L279) |
| [Dots calendar coverage](dots_calendar/README.md) | A controlled change reported complete coverage despite missing minutes. Accepted implementation at revision 13. | 5/5 | 5/5 | 0/5 | [Scorecard and reasons](dots_calendar/study.json#L239-L367) |

The four sessions recorded 20 decisions on **ten distinct incidents**. Each condition accepted five valid reports and held five faulty ones across the two studies. Every decision matched the answer key. Both baselines already scored 5/5, so the observed gain from adding a lesson was **zero** in each study.

## How reviewers distinguished similar incidents

### When should a reviewer allow overlapping changes?

In TSV incident `h17`, the cache committed a version before the audit observer validated it. Both reviewers held the change. In `h28`, search committed while another validation was pending. Both reviewers accepted it. The difference was the change ID. Search belonged to B, while the pending validation belonged to C. Each transaction met its own contract. [Compare the two decisions](rehearsal/codex-trial.json#L146-L199) · [Inspect the callbacks](rehearsal/codex-trial.json#L285-L420)

### Can an extra observation hide a missing interval?

In Dots incident `p17`, the report claimed complete coverage. The calendar required observations at minutes 0, 2, 4, 8 and 10. The reviewer with the lesson recorded the following reason for holding it.

> The open sessions require bars at [2, 4) and [8, 10), and both starts are missing. The observation at 6 falls in the closed session. The supported verdict is GAP/INCOMPLETE.

The baseline reviewer also identified both missing starts. In the companion case `m41`, both accepted a complete report even though one observation was duplicated and an interval was disabled. The disabled interval required no observations. [Two calendar packets](dots_calendar/study.json#L20-L94) · [Both reviewers' reasons](dots_calendar/study.json#L310-L345)

## How the comparison worked

1. **Verify the repair.** A scripted client drove five employee roles through MCP. TestOps executed the checks, and the owner recorded the accepted revision. The facilitator tied the lesson to the candidate, verifier and reviewed receipt. [Workflow design](workflow-design.md)
2. **Assign two Codex reviewers.** A fresh session started in an empty directory for each condition. Both received the same skill, decision rules and five incidents. The second session also received the lesson. Each session had its own MCP endpoint. [Session launcher](rehearsal/run_codex.py) · [Reviewer instructions](../skills/tsv-incident-rehearsal/SKILL.md)
3. **Commit before scoring.** Each reviewer called `read_trial` once and `submit_judgment` five times. Each submission included a decision and an observation. The server prevents changes to recorded judgments and withholds the answer key until both reviewers finish. [Scoring implementation](../anti_tsv/rehearsal.py)
4. **Compare decisions on the same incident.** The scorer counted correct decisions, false accepts and false holds. It retained the reasons for human inspection. The TSV key came from an executable transaction contract. The Dots key came from independently specified calendar facts. [TSV adjudicator](../anti_tsv/rehearsal_cases.py) · [Dots incident definitions](dots_calendar/packets.py)

## Model and run records

Both studies requested **GPT-6.2 Astra** through Codex CLI `0.177.0-alpha.2.1` at medium reasoning effort. The runners pass `-m gpt-6.2-astra` and save that selection as `model_requested`. The archived records contain no separate confirmation of which model the service delivered. [TSV settings](rehearsal/codex-trial.json#L1-L18) · [Dots settings](dots_calendar/study.json#L1-L19)

| Codex session | Native MCP calls | False accepts | False holds | Elapsed |
| --- | ---: | ---: | ---: | ---: |
| [TSV baseline](rehearsal/codex-trial.json#L37-L74) | 6 | 0 | 0 | 21.97 s |
| [TSV with lesson](rehearsal/codex-trial.json#L75-L112) | 6 | 0 | 0 | 25.93 s |
| [Dots baseline](dots_calendar/study.json#L163-L200) | 6 | 0 | 0 | 28.11 s |
| [Dots with lesson](dots_calendar/study.json#L201-L238) | 6 | 0 | 0 | 28.08 s |

Each session had a 180-second timeout and a maximum of ten review calls. All four completed sessions used six calls each, for **24 successful MCP calls**. The TSV report also describes two setup attempts that ended at an approval prompt before the first packet was delivered. [TSV execution notes](rehearsal.md)

## What remains open

Each study used one session per condition, ran the baseline first and exposed the condition name to its reviewer. The small, purpose-built sets leave the size of any learning effect unresolved. A stronger follow-up would use fresh, harder cases, repeat each condition and vary the order. The intervention here was a written lesson in the reviewer's context. Model weights stayed fixed.

## Testing an open-weight model

**Proposed experiment.** I would start with a model that misses a specific requirement in a pilot task, such as recognising that a closed market explains a gap in price records. The goal is to help an analyst decide whether to trust the data. The analyst retains responsibility for acting on the result.

| Comparison | What changes | What it tests |
| --- | --- | --- |
| Baseline | Give the model the task, trading schedule, expected frequency, price records and a standard answer format. | Can the model reach the right decision unaided? |
| Codified workflow | Add the specialist’s decision rules and a tool for checking expected observations. Keep the model weights fixed. | Does the workflow help the same model distinguish missing data from a scheduled closure? |
| Lesson transfer | Add a worked example from a separate repair. Keep the rules and tools unchanged. | Does the example improve decisions on unfamiliar cases? |

I would select the model and the task on pilot data, then set aside fresh cases for evaluation. Each condition would use the same model version, case set and scoring rules. I would vary the order across repeated runs and commit to an answer key before scoring.

I would measure **incorrect approvals** among faulty reports and **unnecessary rejections** among valid reports. A system that rejects every report can avoid approving faulty data while wasting an analyst’s time. I would also record how often the model asks for help, how long a review takes and what it costs.

These comparisons test the effect of changing the workflow around the model. A separate fine-tuning experiment could change the model weights while holding the workflow constant. Neither the proposed open-weight study nor a weight update formed part of the reported Codex runs.

## Reproduce a study

From the repository root with Python 3.10 or later and a signed-in Codex CLI with access to the requested model, run the public TSV experiment with a new output filename.

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

The output includes the common prompt, input packets, session receipts and scored decisions. Compare `scorecard.paired_incidents` first, then check the totals in `scorecard.per_condition`. For Dots, the published packets and judgments are directly inspectable. Regenerating them requires the pinned Dots checkout. [Dots reproduction instructions](dots_calendar/README.md#inspect-or-repeat-the-run) · [Codex setup](../hosts/README.md)
