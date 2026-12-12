# Anti-TSV · Software engineering with Codex and MCP

**Ntshembho Mhlongo** · AI engineering and independent research · [Simulate Learning studies](research/README.md) · [Codex setup](hosts/README.md) · [Employer lab](employer_lab/README.md)

**The service reported success. One component had committed the wrong version.** In incident `h46`, the mirror validated configuration D-2 and then committed D-1. Both Codex reviewers caught the mismatch and held the release. [Incident trace](research/rehearsal/codex-trial.json#L421-L468) · [Reviewer decisions](research/rehearsal/codex-trial.json#L199-L230)

I built a Python workflow that turns a defect from my Six Vessel (TSV) project into an engineering assignment. Five roles exchange work through the Model Context Protocol (MCP). TestOps runs the checks on the submitted code. An append-only SQLite journal ties the review and final decision to that exact candidate. A facilitator can then use the accepted repair to test how Codex reviewers handle unfamiliar incidents. [Architecture and trade-offs](research/workflow-design.md)

## Codex studies with GPT-6.2 Astra

Does a lesson from a verified repair change the next reviewer's decisions? Each study paired two fresh Codex sessions configured for **GPT-6.2 Astra** (`gpt-6.2-astra`, medium reasoning). Both reviewers received the same five incidents. Only one received the lesson.

| Review task | Baseline | With lesson | Change in correct decisions | Evidence |
| --- | ---: | ---: | ---: | --- |
| [TSV configuration changes](research/rehearsal.md) · Check callback order, payloads and rollback | 5/5 | 5/5 | 0 | [Ten judgments](research/rehearsal/codex-trial.json#L146-L277) |
| [Dots calendar coverage](research/dots_calendar/README.md) · Check missing observations against actual session boundaries | 5/5 | 5/5 | 0 | [Ten judgments](research/dots_calendar/study.json#L273-L365) |

Four sessions made **24 successful MCP calls** and recorded **20 judgments on ten distinct incidents**. Both baselines reached the maximum score, leaving no room to measure an improvement. Scripted drivers submitted and verified the candidate repairs. The Codex reviewers judged the follow-up incidents. [Study design, model settings and limitations](research/README.md)

## Run the workflow

From a clone with Python 3.10 or later, replay the original TSV repair locally.

```sh
python -m anti_tsv.demo
```

The faulty test fake commits the first observer's change while the second observer can still reject it. The first candidate passes **1/7 checks** and matches **1/6 reference traces**. The corrected fake passes **7/7** and matches **6/6**. A fresh process recovers the accepted decision at revision 9. [Source and provenance](anti_tsv/fixtures/config_parity/UPSTREAM.md)

**Exercise the Codex integration.** With Codex CLI on your path, run these commands in a virtual environment. The driver calls all five roles through the Codex app-server, then opens a second session to read back the decision. This check runs without a model turn. [Recorded app-server run](hosts/codex-run.json)

```sh
python -m pip install .
python hosts/check_codex.py
```

**Run a fresh pair of Codex reviewers.** This command starts two model sessions. It requires a signed-in Codex CLI with access to the requested model and a new output filename. [Experiment procedure](research/rehearsal.md)

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

**Try the employer lab offline.** Run `python -m employer_lab` to investigate a catalogue rollout where search passes its smoke test but the next product disappears. The lab exercises all eight role endpoints and includes an editable repair exercise. [Assignment](employer_lab/README.md) · [Worked results](employer_lab/SAMPLE_RUN.md)

## How the five roles hand off a repair

| AI employee | What it receives and decides | What the next role receives |
| --- | --- | --- |
| Requirements Engineering Liaison | An approved requirement for configuration-observer parity. Freezes the allowed edit and the observable acceptance criteria. | A work order for the developer with requirement and verifier digests. |
| Bespoke Implementation Detail Coder | A scoped repair to the test fake. Selects or prepares the candidate bytes. | TestOps receives the submitted SHA-256 and the revision to qualify. |
| Lead TestOps Engineer | A candidate digest. Runs seven acceptance methods and compares six traces for callback order, actor, payload and reported outcome. | A receipt and the first distinguishing mismatch in each divergent trace. Missing evidence leaves TestOps responsible. |
| Bespoke Multidisciplinary Code Reviewer | The receipt for the exact candidate. Explains whether the evidence supports acceptance. | A recommendation and rationale bound to the reviewed receipt. |
| Change owner | The recommendation and independent result. Returns the case or accepts the qualifying revision. | Either a rework assignment or an accepted dossier available to the rehearsal facilitator. |

With a retained journal, a reader can inspect any earlier revision, including the rejected evidence. Identical retries recover the original result. Concurrent writers that start from the same revision cannot both advance it. [State transitions and design decisions](research/workflow-design.md)

The same five roles qualified three versions of the Dots calendar under 24 native tests. The archived implementation passed 14, a deliberately altered version passed 23, and the maintained version passed all 24. The altered version listed the missing minutes correctly while declaring the window complete. [Dots engineering report](research/dots_calendar/README.md)

## Connect a Codex worker

| Capability | MCP surface | Agent guidance |
| --- | --- | --- |
| Engineering handoff | Open the work order, read the dossier and submit a pinned candidate. | [Handoff skill](skills/tsv-engineering-handoff/SKILL.md) |
| Repair qualification | Verify, review, record the disposition and retrieve earlier evidence. Handoff and qualification share a journal. | [Qualification skill](skills/tsv-repair-qualification/SKILL.md) |
| TestOps incident rehearsal | Open the study, issue separate assessor packets, freeze judgments and score the pair. | [Rehearsal skill](skills/tsv-incident-rehearsal/SKILL.md) |

After installation, `python hosts/config.py codex liaison --db workflow.sqlite` prints the configuration for one role. Give each Codex worker its assigned endpoint and use the same absolute journal path across processes. Each server fixes the role at launch. Local operators with direct file access are trusted. [Codex setup and evidence](hosts/README.md) · [Case assignment and receipt hooks](hooks/README.md) · [Packaged release](https://github.com/starchaserhome2-sys/anti-tsv-workflows/releases/tag/v0.1.0)

## Reproduce the engineering evidence

```sh
python cases/change-review/replay.py
python -m unittest discover -s tests -v
python quality/fitness.py --json
python -m pip wheel --no-deps --wheel-dir dist .
python quality/wheel_smoke.py dist
```

The first command compares two review rules over the archived observations. The fitness functions regenerate those observations from executable code, check import boundaries, and rediscover every role's tools in fresh processes. The final command installs the built wheel outside the checkout and runs the repair and rehearsal through stdio. [Five test tiers and their failure cases](quality/README.md) · [MCP protocol choices](research/mcp-standard.md)

Ntshembho Mhlongo authored *Simulate Learning*, directed the engineering requirements and selected the acceptance criteria. Implementation, testing and documentation used AI assistance. The TSV fixture is public. Replaying the Dots qualification requires the pinned Dots source files. [Original research and attribution](research/simulate-learning.md)
