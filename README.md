# Anti-TSV · AI engineering workflows

**Ntshembho Mhlongo | Applied AI engineering and independent research**

A configuration service and its test fake both returned success. The fake had already committed the first observer's change before the second observer finished validating. If the second observer rejected the change, the two implementations left different histories. This repository turns that defect from my Six Vessel (TSV) project into a working example of how AI employees can hand off engineering work, qualify a repair and test a lesson on a new incident.

**Applied to Dots-MLQAHFTSS.** The same role workflow ran the Dots calendar code against 24 native checks. It returned an archived candidate that had passed its original tests, caught a false claim of complete market-data coverage, and accepted the maintained implementation. Two fresh Codex reviewers then judged five new incidents. [Field report and recorded evidence](research/dots_calendar/README.md)

**Try the employer lab.** A catalogue search test passes, a writer vetoes an index change, and the next SKU disappears from search. Run the failing application, try repairing it, or inspect a completed run. The lab covers every tool exposed by the eight role endpoints. [Test codebase and quick start](employer_lab/README.md) · [Worked results](employer_lab/SAMPLE_RUN.md)

```sh
python -m employer_lab
```

**Replay just the original nine-step review.** From a clone with Python 3.10 or later:

```sh
python -m anti_tsv.demo
```

Five role-bound employees exchange one SQLite dossier over MCP stdio. The first candidate passes **1/7 acceptance checks** and matches **1/6 reference traces**. The reviewer sends it back. The corrected Python fake passes **7/7** and matches **6/6**. A new process reads the accepted decision at revision 9. The demo drives the roles deterministically and runs the actual verifier. [Client evidence](hosts/README.md) · [Inspect the seed, repair and provenance](anti_tsv/fixtures/config_parity/UPSTREAM.md)

## Follow one commission

| AI employee | What it receives and decides | What the next role receives |
| --- | --- | --- |
| Requirements Engineering Liaison | An approved requirement for configuration-observer parity. Freezes the allowed edit and the observable acceptance criteria. | A work order for the developer with requirement and verifier digests. |
| Bespoke Implementation Detail Coder | A scoped repair to the test fake. Selects or prepares the candidate bytes. | TestOps receives the submitted SHA-256 and the revision to qualify. |
| Lead TestOps Engineer | A candidate digest. Runs seven acceptance methods and compares six traces for callback order, actor, payload and reported outcome. | A receipt and the first distinguishing mismatch in each divergent trace. Missing evidence leaves TestOps responsible. |
| Bespoke Multidisciplinary Code Reviewer | The receipt for the exact candidate. Explains whether the evidence supports acceptance. | A recommendation and rationale bound to the reviewed receipt. |
| Change owner | The recommendation and independent result. Returns the case or accepts the qualifying revision. | Either a rework assignment or an accepted dossier available to the rehearsal facilitator. |

With a retained journal, a reader can inspect any earlier revision, including the rejected evidence. Identical retries recover the original result. Concurrent writers that start from the same revision cannot both advance it. [State transitions and design decisions](research/workflow-design.md)

## Where Simulate Learning happens

My *Simulate Learning* research starts with the product of a digital enterprise, identifies the employees who deliver it and models the decisions and handoffs in their work. The table above is the software-development application. The package also makes one question about learning experimentally testable. A TestOps facilitator freezes a lesson from an accepted repair. Two fresh assessors review the same five new incidents. Only one receives the lesson. They commit their decisions before the scorer reveals the comparison. One incident permits interleaving between **different** configuration changes, which tests whether an assessor overgeneralizes the original failure. [Research and attribution](research/simulate-learning.md) · [Rehearsal method and results](research/rehearsal.md)

**First paired result.** Two fresh Codex model sessions each made six successful MCP calls and scored **5/5**. Both identified the permissible interleaving and caught the payload and rollback defects. The lesson added **zero correct decisions** in this pair. The baseline already reached the fixture's accuracy ceiling. [Read the ten judgments and scorecard](research/rehearsal/codex-trial.json)

## Use the bundle

| Capability | MCP surface | Agent guidance |
| --- | --- | --- |
| Engineering handoff | Open the work order, read the dossier and submit a pinned candidate. | [Handoff skill](skills/tsv-engineering-handoff/SKILL.md) |
| Repair qualification | Verify, review, record the disposition and retrieve earlier evidence. Handoff and qualification share a journal. | [Qualification skill](skills/tsv-repair-qualification/SKILL.md) |
| TestOps incident rehearsal | Open the study, issue separate assessor packets, freeze judgments and score the pair. | [Rehearsal skill](skills/tsv-incident-rehearsal/SKILL.md) |

Install from a clone with `python -m pip install .` in a virtual environment, or install the wheel from the [packaged release](https://github.com/starchaserhome2-sys/anti-tsv-workflows/releases/tag/v0.1.0). Launch an individual endpoint with `python -m anti_tsv.server --role liaison --db workflow.sqlite`. Give a worker its assigned endpoint. Use one absolute database path across processes. The role is fixed at process launch. Local operators with direct file access are trusted. See the host configurations for **Codex, Antigravity and Hermes Agent**, including what ran through each client. [Host setup and measured compatibility](hosts/README.md) · [Optional case-assignment and receipt hooks](hooks/README.md)

## Reproduce the engineering evidence

```sh
python cases/change-review/replay.py
python -m unittest discover -s tests -v
python quality/fitness.py --json
python -m pip wheel --no-deps --wheel-dir dist .
python quality/wheel_smoke.py dist
```

The first command compares two review rules over the archived observations. The fitness functions regenerate those observations from executable code, check import boundaries, and rediscover every role's tools in fresh processes. The final command installs the built wheel outside the checkout and runs the repair and rehearsal through stdio. [Five test tiers and their failure cases](quality/README.md) · [MCP protocol choices](research/mcp-standard.md)

Ntshembho Mhlongo authored the research framework, directed the engineering requirements and selected the acceptance criteria. This repository uses AI-assisted implementation, testing and documentation. The studies use synthetic configurations and independently reproducible local fixtures.
